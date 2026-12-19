"""Just enough Markdown: front matter, heading sections (ATX and setext, ignoring fenced code) and search chunks.

Every section and chunk keeps 1-based, inclusive line numbers of the original file so that results can be cited as
``path:start-end``.
"""
import re
from dataclasses import dataclass, field

_ATX = re.compile(r"^ {0,3}(#{1,6})[ \t]+(.*?)[ \t]*#*[ \t]*$")
_FENCE = re.compile(r"^ {0,3}(```|~~~)")
_SETEXT_1 = re.compile(r"^ {0,3}=+[ \t]*$")
_SETEXT_2 = re.compile(r"^ {0,3}-{2,}[ \t]*$")
_NOT_PARAGRAPH = re.compile(r"^\s*([-*+>|#]|\d+[.)]\s|```|~~~)")
_INLINE = re.compile(r"[*_`]+|\[([^\]]*)\]\([^)]*\)")

MAX_CHUNK_LINES = 40


@dataclass
class Section:
    level: int            # 1-6; 0 for text before the first heading
    title: str            # heading text without markup
    path: tuple           # titles from the top-level heading down to this one
    start: int            # line of the heading (1-based)
    end: int              # last line before the next heading of any level
    subtree_end: int = 0  # last line before the next heading of the same or a higher level
    setext: bool = False  # heading underlined with === or ---, so its body starts one line later
    parent: "Section" = field(default=None, repr=False, compare=False)
    children: list = field(default_factory=list, repr=False, compare=False)

    @property
    def body_start(self):
        """First line after the heading."""
        return self.start + (0 if self.level == 0 else 2 if self.setext else 1)


@dataclass
class Chunk:
    path: str             # file, relative to the project root, with forward slashes
    kind: str
    heading: tuple        # heading path
    start: int
    end: int
    text: str             # the lines start..end, as written


def plain(text):
    """Heading or label text without emphasis, code marks or link targets."""
    return _INLINE.sub(lambda m: m.group(1) or "", text).strip()


def split_front_matter(lines):
    """YAML-style front matter (``---`` … ``---``) as a flat dict of lower-case keys, and the first content index."""
    if not lines or lines[0].strip() != "---":
        return {}, 0
    meta, last_key = {}, None
    for i in range(1, min(len(lines), 200)):
        line = lines[i]
        if line.strip() in ("---", "..."):
            return meta, i + 1
        item = re.match(r"^\s+-\s+(.*)$|^-\s+(.*)$", line)
        if item and last_key:  # a YAML list under the previous key ("paths:\n  - src/**")
            value = (item.group(1) or item.group(2)).strip().strip("'\"")
            meta[last_key] = (meta[last_key] if isinstance(meta[last_key], list) else []) + [value]
            continue
        key, sep, value = line.partition(":")
        if sep and key.strip() and not key.startswith((" ", "\t")):
            last_key = key.strip().lower()
            meta[last_key] = value.strip().strip("'\"")
    return {}, 0


def sections(lines, first=0):
    """The heading sections of ``lines`` (a list of strings without line endings), starting at index ``first``."""
    found = []
    in_fence = None
    for i in range(first, len(lines)):
        line = lines[i]
        fence = _FENCE.match(line)
        if fence:
            if in_fence is None:
                in_fence = fence.group(1)
            elif fence.group(1) == in_fence:
                in_fence = None
            continue
        if in_fence:
            continue
        atx = _ATX.match(line)
        if atx:
            found.append([len(atx.group(1)), plain(atx.group(2)), i + 1, False])
            continue
        if i + 1 < len(lines) and line.strip() and not _NOT_PARAGRAPH.match(line) \
                and (i == first or not lines[i - 1].strip()):
            underline = lines[i + 1]
            if _SETEXT_1.match(underline):
                found.append([1, plain(line), i + 1, True])
            elif _SETEXT_2.match(underline):
                found.append([2, plain(line), i + 1, True])
    result = []
    first_heading = found[0][2] if found else len(lines) + 1
    if any(lines[j].strip() for j in range(first, first_heading - 1)):
        result.append(Section(0, "", (), first + 1, first_heading - 1, first_heading - 1))
    stack = []
    for n, (level, title, start, setext) in enumerate(found):
        end = (found[n + 1][2] - 1) if n + 1 < len(found) else len(lines)
        while stack and stack[-1].level >= level:
            stack.pop()
        section = Section(level, title, tuple(s.title for s in stack) + (title,), start, end, setext=setext)
        if stack:
            section.parent = stack[-1]
            stack[-1].children.append(section)
        stack.append(section)
        result.append(section)
    for n, section in enumerate(result):
        section.subtree_end = len(lines)
        if section.level == 0:
            section.subtree_end = section.end
            continue
        for later in result[n + 1:]:
            if later.level <= section.level:
                section.subtree_end = later.start - 1
                break
    return result


def last_content_line(lines, start, end):
    """``end`` moved up past trailing blank lines (never above ``start``), so citations end on content."""
    while end > start and not lines[end - 1].strip():
        end -= 1
    return end


def text_of(lines, start, end):
    """Lines ``start``..``end`` (1-based, inclusive) joined, with trailing blank lines removed."""
    return "\n".join(lines[start - 1:end]).rstrip()


def chunks(rel_path, kind, lines, file_sections):
    """Search chunks: one per section with content, long sections split at blank lines into windows."""
    out = []
    for section in file_sections:
        body_start = section.body_start
        end = section.end
        while end >= body_start and not lines[end - 1].strip():
            end -= 1
        if end < body_start:
            continue  # a heading with nothing under it; its title still reaches its children's heading paths
        window_start = section.start
        while window_start <= end:
            window_end = min(end, window_start + MAX_CHUNK_LINES - 1)
            if window_end < end:
                for j in range(window_end, window_start + MAX_CHUNK_LINES // 2, -1):
                    if not lines[j - 1].strip():
                        window_end = j
                        break
            out.append(Chunk(rel_path, kind, section.path, window_start, window_end,
                             text_of(lines, window_start, window_end)))
            window_start = window_end + 1
            while window_start <= end and not lines[window_start - 1].strip():
                window_start += 1
    return out
