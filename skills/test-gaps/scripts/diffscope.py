"""What a change touched: unified-diff parsing, languages, test files, strings and comments, and functions.

Shared by map_tests.py and mutate_diff.py. Python 3 standard library only. Everything here is a heuristic
that reads text: it does not compile, resolve types or follow reflection.
"""

from __future__ import annotations

import os
import re
import subprocess
from dataclasses import dataclass, field

# ---------------------------------------------------------------------------------------------- the diff


@dataclass
class FileChange:
    path: str                                   # new path, relative to the project root, with '/'
    added: dict[int, str] = field(default_factory=dict)   # new-file line number -> added text
    deleted_at: set[int] = field(default_factory=set)     # new-file line where removed lines used to be
    new_file: bool = False
    deleted: bool = False

    @property
    def touched(self) -> set[int]:
        return set(self.added) | self.deleted_at


_HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


def _strip_prefix(p: str) -> str:
    p = p.strip().split("\t")[0]
    if p.startswith('"') and p.endswith('"'):
        p = p[1:-1]
    if p == "/dev/null":
        return p
    if p.startswith(("a/", "b/")):
        p = p[2:]
    return p.replace("\\", "/")


def parse_diff(text: str) -> dict[str, FileChange]:
    """Unified diff (git or plain `diff -u`) -> changes per file, keyed by the new path."""
    files: dict[str, FileChange] = {}
    cur: FileChange | None = None
    old_path = None
    new_line = 0
    old_left = new_left = 0   # lines of the current hunk still to come, per side
    for raw in text.splitlines():
        line = raw.rstrip("\r")
        in_hunk = old_left > 0 or new_left > 0
        if not in_hunk and (line.startswith("diff --git ") or line.startswith("diff -")):
            cur = None
            continue
        if line.startswith("--- ") and not in_hunk:
            old_path = _strip_prefix(line[4:])
            continue
        if line.startswith("+++ ") and not in_hunk:
            new_path = _strip_prefix(line[4:])
            deleted = new_path == "/dev/null"
            path = old_path if deleted else new_path
            cur = files.setdefault(path, FileChange(path=path))
            cur.new_file = old_path == "/dev/null"
            cur.deleted = deleted
            continue
        m = _HUNK.match(line)
        if m and cur is not None and not in_hunk:
            old_left = int(m.group(2)) if m.group(2) is not None else 1
            new_left = int(m.group(4)) if m.group(4) is not None else 1
            new_line = int(m.group(3))
            if new_left == 0:   # pure deletion: the hunk says "after line N"
                new_line += 1
            continue
        if not in_hunk or cur is None:
            continue
        if line.startswith("+"):
            cur.added[new_line] = line[1:]
            new_line += 1
            new_left -= 1
        elif line.startswith("-"):
            cur.deleted_at.add(max(new_line, 1))
            old_left -= 1
        elif line.startswith("\\"):
            pass   # "\ No newline at end of file"
        else:   # context (some tools strip the leading space of an empty context line)
            new_line += 1
            old_left -= 1
            new_left -= 1
    return {p: c for p, c in files.items() if not c.deleted}


def git_diff(root: str, revs: list[str]) -> str:
    cmd = ["git", "-C", root, "diff", "--no-color", "--no-ext-diff", "-U0", *revs]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        raise RuntimeError(f"git diff failed: {res.stderr.strip()}")
    return res.stdout


def load_diff(root: str, diff_file: str | None, git_revs: list[str] | None) -> tuple[dict[str, FileChange], str]:
    """The change to judge, from a diff file or from git; returns (changes, description of the source)."""
    if diff_file:
        with open(diff_file, encoding="utf-8", errors="replace") as f:
            return parse_diff(f.read()), diff_file
    revs = git_revs or ["HEAD"]
    return parse_diff(git_diff(root, revs)), "git diff " + " ".join(revs)


# ---------------------------------------------------------------------------------------------- files

LANGUAGES = {".py": "python", ".java": "java", ".kt": "kotlin", ".kts": "kotlin", ".cs": "csharp",
             ".js": "js", ".jsx": "js", ".mjs": "js", ".cjs": "js", ".ts": "ts", ".tsx": "ts", ".mts": "ts"}

SKIP_DIRS = {".git", ".hg", ".svn", "node_modules", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache",
             ".tox", ".venv", "venv", "env", "build", "target", "dist", "out", "bin", "obj", ".gradle", ".idea",
             ".next", "coverage", ".codegraph"}


def language_of(path: str) -> str | None:
    return LANGUAGES.get(os.path.splitext(path)[1].lower())


_TEST_DIRS = {"test", "tests", "__tests__", "spec", "specs", "testing", "androidtest", "unittest", "unittests"}


def is_test_file(path: str) -> bool:
    p = path.replace("\\", "/")
    parts = [s.lower() for s in p.split("/")]
    name = parts[-1]
    stem, ext = os.path.splitext(name)
    if ext == ".py":
        if stem.startswith("test_") or stem.endswith("_test") or stem == "conftest":
            return True
    elif ext in (".java", ".kt", ".kts", ".cs"):
        original_stem = os.path.splitext(p.split("/")[-1])[0]   # case matters: FeeTest, not Contest or Credit
        if re.search(r"(?:Test|Tests|Spec|IT|TestCase)$", original_stem):
            return True
    elif ext in (".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".mts"):
        if re.search(r"\.(test|spec)$", stem):
            return True
    if any(d in _TEST_DIRS or d.endswith((".tests", ".test")) for d in parts[:-1]):
        return True
    # Gradle/Maven layout: src/test/..., src/integrationTest/...
    return any(d.endswith("test") and i > 0 and parts[i - 1] == "src" for i, d in enumerate(parts[:-1]))


def walk_sources(root: str):
    """Relative paths ('/') of every file in a supported language, skipping build and VCS folders."""
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and not d.startswith("."))
        for fn in sorted(filenames):
            if language_of(fn):
                yield os.path.relpath(os.path.join(dirpath, fn), root).replace("\\", "/")


def read_text(path: str) -> str:
    with open(path, encoding="utf-8", errors="replace", newline="") as f:
        return f.read()


# ---------------------------------------------------------------------------------------------- masking

STRING = "\x01"   # stands for every character of a string literal (quotes included)


def mask(text: str, lang: str) -> str:
    """Same length as `text`, newlines kept; string literals become STRING characters and comments become
    spaces, so that code patterns are only searched in code."""
    out = list(text)
    n = len(text)
    i = 0

    def blank(a, b, ch):
        for k in range(a, b):
            if out[k] not in "\r\n":
                out[k] = ch

    while i < n:
        c = text[i]
        if lang == "python":
            if c == "#":
                j = text.find("\n", i)
                j = n if j < 0 else j
                blank(i, j, " ")
                i = j
                continue
            m = re.match(r"(?i)(rb|br|rf|fr|r|b|f|u)?('''|\"\"\"|'|\")", text[i:i + 5])
            if m and (i == 0 or not (text[i - 1].isalnum() or text[i - 1] == "_") or not m.group(1)):
                prefix, q = m.group(1) or "", m.group(2)
                raw = "r" in prefix.lower()
                j = i + len(prefix) + len(q)
                while j < n:
                    if not raw and text[j] == "\\":
                        j += 2
                        continue
                    if text.startswith(q, j):
                        j += len(q)
                        break
                    if len(q) == 1 and text[j] == "\n":
                        break
                    j += 1
                blank(i, min(j, n), STRING)
                i = j
                continue
            i += 1
            continue
        # C-like languages
        if text.startswith("//", i):
            j = text.find("\n", i)
            j = n if j < 0 else j
            blank(i, j, " ")
            i = j
            continue
        if text.startswith("/*", i):
            j = text.find("*/", i + 2)
            j = n if j < 0 else j + 2
            blank(i, j, " ")
            i = j
            continue
        if text.startswith('"""', i) and lang in ("kotlin", "java", "csharp"):
            j = text.find('"""', i + 3)
            j = n if j < 0 else j + 3
            while j < n and text[j] == '"':
                j += 1
            blank(i, j, STRING)
            i = j
            continue
        if lang == "csharp" and text.startswith(('@"', '$@"', '@$"'), i):
            j = text.find('"', i) + 1
            while j < n:
                if text[j] == '"':
                    if j + 1 < n and text[j + 1] == '"':
                        j += 2
                        continue
                    j += 1
                    break
                j += 1
            blank(i, j, STRING)
            i = j
            continue
        if c in "\"'" or (c == "`" and lang in ("js", "ts")):
            j = i + 1
            while j < n:
                if text[j] == "\\":
                    j += 2
                    continue
                if text[j] == c:
                    j += 1
                    break
                if text[j] == "\n" and c != "`":
                    break
                j += 1
            blank(i, min(j, n), STRING)
            i = j
            continue
        i += 1
    return "".join(out)


# ---------------------------------------------------------------------------------------------- functions


@dataclass
class Function:
    name: str
    qualname: str
    start: int      # 1-based, the declaration line
    end: int        # 1-based, inclusive
    kind: str = "function"   # function | test | class

    def contains(self, line: int) -> bool:
        return self.start <= line <= self.end


_KEYWORDS = {"if", "for", "while", "switch", "catch", "return", "new", "throw", "else", "when", "try", "do",
             "synchronized", "using", "lock", "foreach", "fixed", "typeof", "sizeof", "nameof", "await", "yield",
             "function", "super", "this", "assert", "in", "is", "as", "case", "with", "elif", "not", "and", "or"}


def _indent(s: str) -> int:
    return len(s) - len(s.lstrip(" \t"))


def _python_functions(lines: list[str], masked: list[str]) -> list[Function]:
    out: list[Function] = []
    stack: list[tuple[int, str]] = []   # (indent, class name)
    defs = []

    def ignorable(idx: int) -> bool:   # blank, or the inside of a multi-line string
        ml = masked[idx]
        return not ml.strip() or (ml.lstrip(" \t").startswith(STRING) and idx > 0
                                  and masked[idx - 1].endswith(STRING))

    for idx, ml in enumerate(masked):
        if ignorable(idx):
            continue
        ind = _indent(ml)
        while stack and stack[-1][0] >= ind:
            stack.pop()
        m = re.match(r"\s*(?:async\s+)?(def|class)\s+(\w+)", ml)
        if m:
            qual = ".".join([s[1] for s in stack] + [m.group(2)])
            defs.append((idx, ind, m.group(1), m.group(2), qual))
            stack.append((ind, m.group(2)))
    for idx, ind, kind, name, qual in defs:
        end = idx
        j = idx + 1
        # the signature may continue over several lines, until the line ending with ':'
        while j < len(masked):
            ml = masked[j]
            if not ignorable(j) and _indent(ml) <= ind and not re.match(r"\s*[)\]]", ml):
                break
            if ml.strip():
                end = j
            j += 1
        out.append(Function(name=name, qualname=qual, start=idx + 1, end=end + 1,
                            kind="class" if kind == "class" else "function"))
    return out


_DECL_PATTERNS = {
    "kotlin": [re.compile(r"\bfun\s+(?:<[^>]*>\s*)?(?:[\w.<>?]+\.)?(`[^`]+`|\w+)\s*\("),
               re.compile(r"^\s*(init)\s*\{")],   # initializer blocks run whenever the class is built
    "java": [re.compile(r"^\s*(?:@\w+(?:\([^)]*\))?\s+)*(?:[\w$<>\[\],.?]+\s+)+([A-Za-z_$][\w$]*)\s*\(")],
    "csharp": [re.compile(r"^\s*(?:\[[^\]]*\]\s*)*(?:[\w<>\[\],.?]+\s+)+([A-Za-z_]\w*)\s*(?:<[^>]*>)?\s*\(")],
    "js": [re.compile(r"\bfunction\s*\*?\s*([A-Za-z_$][\w$]*)\s*\("),
           re.compile(r"^\s*(?:export\s+)?(?:default\s+)?(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*(?::[^=]+)?=\s*"
                      r"(?:async\s*)?(?:function\b|\([^)]*\)\s*(?::[^=]+)?=>|[A-Za-z_$][\w$]*\s*=>)"),
           re.compile(r"^\s*(?:(?:public|private|protected|static|async|readonly|override|get|set|abstract)\s+)*"
                      r"([A-Za-z_$][\w$]*)\s*(?:<[^>]*>)?\s*\([^)]*\)?\s*(?::\s*[^{=;]+)?\{?\s*$"),
           re.compile(r"^\s*(?:(?:public|private|protected|static|readonly)\s+)*([A-Za-z_$][\w$]*)\s*=\s*"
                      r"(?:async\s*)?\([^)]*\)\s*(?::[^=]+)?=>")],
}
_DECL_PATTERNS["ts"] = _DECL_PATTERNS["js"]
_CLASS = re.compile(r"\b(?:class|interface|object|record|struct|enum)\s+(\w+)")


def _body_end(masked_text: str, line_starts: list[int], start_off: int, decl_line: int, lang: str,
              mlines: list[str]) -> int | None:
    """Line (0-based) where a declaration that starts at `start_off` ends, or None if it is not a definition."""
    depth = 0
    i = start_off
    n = len(masked_text)
    limit = line_starts[min(decl_line + 8, len(line_starts) - 1)] if decl_line + 8 < len(line_starts) else n
    while i < n and i < limit:
        c = masked_text[i]
        if c in "([":
            depth += 1
        elif c in ")]":
            depth -= 1
        elif depth == 0 and c == "{":
            # match the braces
            b = 0
            j = i
            while j < n:
                if masked_text[j] == "{":
                    b += 1
                elif masked_text[j] == "}":
                    b -= 1
                    if b == 0:
                        return _line_of(line_starts, j)
                j += 1
            return len(line_starts) - 1
        elif depth == 0 and c == ";":
            return _line_of(line_starts, i)
        elif depth == 0 and (masked_text.startswith("=>", i) or (c == "=" and lang == "kotlin"
                             and not masked_text.startswith("==", i) and masked_text[i - 1] not in "!<>=")):
            k = i + (2 if masked_text.startswith("=>", i) else 1)
            while k < n and masked_text[k] in " \t":
                k += 1
            if k < n and masked_text[k] == "{":
                i = k   # `=> {`: a block body, matched as braces on the next step
                continue
            # expression body: until the indentation returns to the declaration's level
            ind = _indent(mlines[decl_line])
            end = _line_of(line_starts, i)
            k = end + 1
            while k < len(mlines):
                if mlines[k].strip():
                    if _indent(mlines[k]) <= ind:
                        break
                    end = k
                k += 1
            return end
        elif depth < 0:
            return None
        i += 1
    return None


def _line_of(line_starts: list[int], offset: int) -> int:
    lo, hi = 0, len(line_starts) - 1
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if line_starts[mid] <= offset:
            lo = mid
        else:
            hi = mid - 1
    return lo


def _brace_functions(text: str, masked_text: str, lang: str) -> list[Function]:
    mlines = masked_text.split("\n")
    line_starts = [0]
    for ln in mlines[:-1]:
        line_starts.append(line_starts[-1] + len(ln) + 1)
    found: list[Function] = []
    classes: list[tuple[int, int, str]] = []
    for idx, ml in enumerate(mlines):
        cm = _CLASS.search(ml)
        if cm and "(" not in ml[:cm.start()]:
            end = _body_end(masked_text, line_starts, line_starts[idx] + cm.end(), idx, lang, mlines)
            if end is not None:
                classes.append((idx, end, cm.group(1)))
        for pat in _DECL_PATTERNS.get(lang, []):
            m = pat.search(ml)
            if not m:
                continue
            name = m.group(1).strip("`")
            if name in _KEYWORDS or name[0].isdigit():
                continue
            first = ml.strip().split()[0] if ml.strip() else ""
            if first in ("return", "throw", "new", "else", "await", "case", "yield", "if", "while", "for"):
                continue
            if lang in ("js", "ts") and pat is _DECL_PATTERNS["js"][2] and not ml.rstrip().endswith("{") \
                    and not mlines[min(idx + 1, len(mlines) - 1)].strip().startswith("{"):
                continue
            paren = ml.find("(", m.end(1))
            end = _body_end(masked_text, line_starts, line_starts[idx] + max(paren, m.end(1)), idx, lang, mlines)
            if end is None:
                continue
            found.append(Function(name=name, qualname=name, start=idx + 1, end=end + 1))
            break
    for f in found:
        owners = [c for c in classes if c[0] + 1 <= f.start <= c[1] + 1 and c[0] + 1 != f.start]
        if owners:
            f.qualname = max(owners, key=lambda c: c[0])[2] + "." + f.name
    return found + [Function(name=c[2], qualname=c[2], start=c[0] + 1, end=c[1] + 1, kind="class") for c in classes]


def functions(text: str, lang: str) -> list[Function]:
    """Functions, methods and classes declared in a source file (classes have kind 'class')."""
    masked_text = mask(text.replace("\r\n", "\n"), lang)
    if lang == "python":
        return _python_functions(text.replace("\r\n", "\n").split("\n"), masked_text.split("\n"))
    return _brace_functions(text, masked_text, lang)


def enclosing(funcs: list[Function], line: int) -> Function | None:
    """The innermost function (not class) containing `line`."""
    inside = [f for f in funcs if f.kind != "class" and f.contains(line)]
    return min(inside, key=lambda f: f.end - f.start) if inside else None
