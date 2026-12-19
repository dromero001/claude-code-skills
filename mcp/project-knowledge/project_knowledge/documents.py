"""Parsers for the structured kinds of knowledge: decision records, glossaries, changelogs and rule files.

Each parser takes the file's lines, its front matter and its sections (see ``markdown``) and keeps line ranges for
citations. They accept the formats seen in practice, in English and Spanish:

* ADRs — Michael Nygard's template (``## Status`` section), bullet metadata (``- Status: accepted``), MADR front
  matter (``status: accepted``) and MADR sections (``## Decision Outcome`` / ``### Consequences``).
* Glossaries — the ``domain-glossary`` skill's entries (``### Term`` + ``**Means:**``, ``**Not:**``, ``**Avoid:**``,
  ``**In the code:**``, ``**Decided:**``), plain ``### Term`` + definition, tables with a term column, and
  ``- **Term**: definition`` lists.
* Changelogs — Keep a Changelog (``## [1.2.0] - 2026-05-01``, ``### Added``) and plain ``## 1.2.0 (2026-05-01)``.
* Rules — any Markdown: every list item and paragraph is one rule, under its heading.
"""
import fnmatch
import os
import re
import textwrap
from dataclasses import dataclass, field

from .markdown import last_content_line, plain, text_of
from .text import fold

# --------------------------------------------------------------------------------------------------- decisions

STATUSES = ("proposed", "accepted", "rejected", "deprecated", "superseded")
_STATUS_WORDS = [  # most specific first: "Accepted, superseded by ADR-7" is superseded
    ("superseded", ("superseded", "replaced", "reemplazada", "reemplazado", "sustituida", "sustituido")),
    ("deprecated", ("deprecated", "obsolete", "obsoleta", "obsoleto", "retired", "retirada", "retirado")),
    ("rejected", ("rejected", "declined", "rechazada", "rechazado", "descartada", "descartado")),
    ("accepted", ("accepted", "approved", "adopted", "aceptada", "aceptado", "aprobada", "aprobado")),
    ("proposed", ("proposed", "draft", "pending", "propuesta", "propuesto", "borrador", "pendiente")),
]
_META_LINE = r"^\s*(?:[-*]\s*)?\**\s*({names})\s*\**\s*:\s*\**\s*(.+?)\s*$"
_STATUS_LINE = re.compile(_META_LINE.format(names="status|estado"), re.IGNORECASE)
_DATE_LINE = re.compile(_META_LINE.format(names="date|fecha"), re.IGNORECASE)
_ISO_DATE = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")
_NUMBER_IN_NAME = re.compile(r"^(?:adr)?[-_ ]?0*(\d+)(?=[-_ .])", re.IGNORECASE)
_NUMBER_IN_TITLE = re.compile(r"^(?:ADR[-\s#]*0*(\d+)|0*(\d+)\s*[.:)\-–—])", re.IGNORECASE)
_NUMBER_PREFIX = re.compile(r"^(?:ADR[-\s#]*\d+|\d+)\s*[.:)\-–—]?\s*", re.IGNORECASE)
_ADR_REF = re.compile(r"(?:ADR[-\s#]*0*(\d{1,5}))|(?:\b0*(\d{1,5})-[\w-]+\.md)|(?:\[0*(\d{1,5})\])", re.IGNORECASE)
_SUPERSEDES_LINE = re.compile(r"\b(supersedes|replaces|reemplaza a|reemplaza|sustituye a|sustituye)\b(.*)",
                              re.IGNORECASE)
_SECTION_KEYS = [
    ("context", ("context", "contexto", "background", "antecedentes", "problem", "problema")),
    ("options", ("considered options", "options", "alternatives", "opciones", "alternativas")),
    ("decision", ("decision", "decisión", "resolution", "resolucion")),
    ("consequences", ("consequences", "consecuencias", "implications", "implicaciones")),
]


@dataclass
class Decision:
    id: str
    number: int
    title: str
    status: str            # one of STATUSES, or "unknown"
    status_text: str       # as written ("Superseded by ADR-0005")
    date: str
    path: str
    start: int
    end: int
    text: str
    sections: dict = field(default_factory=dict)   # key -> (title, start, end, text)
    supersedes: list = field(default_factory=list)      # as written, plus what other records say (see below)
    superseded_by: list = field(default_factory=list)
    written: tuple = ((), ())                            # (supersedes, superseded_by) as this file states them

    def __post_init__(self):
        self.written = (tuple(self.supersedes), tuple(self.superseded_by))


def adr_id(number):
    return f"ADR-{number:04d}"


def normalize_status(text):
    folded = set(re.findall(r"[a-z]+", fold(text)))
    for status, words in _STATUS_WORDS:
        if folded & set(words):
            return status
    return "unknown" if not text.strip() else text.strip().split()[0].lower().strip("*_.,")


def _refs(text):
    numbers = []
    for groups in _ADR_REF.findall(text):
        n = int(next(g for g in groups if g))
        if n not in numbers:
            numbers.append(n)
    return [adr_id(n) for n in numbers]


def _first_line(lines, section):
    for j in range(section.start + 1, section.end + 1):
        line = lines[j - 1].strip().lstrip("-* ").strip()
        if line:
            return plain(line)
    return ""


def parse_decision(rel_path, lines, meta, first, file_sections):
    """A ``Decision``, or None when the file is not a decision record (an index or a README in the ADR folder)."""
    h1 = next((s for s in file_sections if s.level == 1), None)
    raw_title = h1.title if h1 else meta.get("title", "")
    name = os.path.basename(rel_path)
    number_match = _NUMBER_IN_NAME.match(name) or None
    number = int(number_match.group(1)) if number_match else None
    if number is None and raw_title:
        title_match = _NUMBER_IN_TITLE.match(raw_title)
        if title_match:
            number = int(title_match.group(1) or title_match.group(2))
    head = lines[first:first + 40]
    status_text = meta.get("status", "")
    if not status_text:
        found = next((m for m in map(_STATUS_LINE.match, head) if m), None)
        status_text = plain(found.group(2)) if found else ""
    if not status_text:
        section = next((s for s in file_sections if fold(s.title) in ("status", "estado")), None)
        status_text = _first_line(lines, section) if section else ""
    if number is None and not status_text:
        return None
    date = meta.get("date", "")
    if not date:
        found = next((m for m in map(_DATE_LINE.match, head) if m), None)
        date = plain(found.group(2)) if found else ""
    if not date:
        section = next((s for s in file_sections if fold(s.title) in ("date", "fecha")), None)
        date = _first_line(lines, section) if section else ""
    if not date:
        found = next((m for m in map(_ISO_DATE.search, lines[first:first + 20]) if m), None)
        date = found.group(1) if found else ""
    title = _NUMBER_PREFIX.sub("", raw_title, count=1) if number is not None else raw_title
    title = title or os.path.splitext(name)[0].replace("-", " ").replace("_", " ")
    status = normalize_status(status_text)
    superseded_by = []
    if status == "superseded":
        after = re.split(r"\b(?:by|por|with|con)\b", status_text, maxsplit=1, flags=re.IGNORECASE)
        superseded_by = _refs(after[1] if len(after) > 1 else status_text)
    supersedes = []
    for line in lines[first:]:
        found = _SUPERSEDES_LINE.search(line)
        if found:
            supersedes += [r for r in _refs(found.group(2)) if r not in supersedes]
    known = {}
    for section in file_sections:
        if section.level < 2:
            continue
        title_folded = fold(section.title)
        for key, names in _SECTION_KEYS:
            if key not in known and any(title_folded.startswith(fold(n)) for n in names):
                end = last_content_line(lines, section.start, section.subtree_end)
                known[key] = (section.title, section.start, end, text_of(lines, section.start, end))
    own_id = adr_id(number) if number is not None else os.path.splitext(name)[0]
    start = first + 1
    while start < len(lines) and not lines[start - 1].strip():
        start += 1
    end = last_content_line(lines, start, len(lines))
    return Decision(own_id, number, plain(title), status, status_text, date, rel_path, start, end,
                    text_of(lines, start, end), known,
                    [r for r in supersedes if r != own_id], [r for r in superseded_by if r != own_id])


def link_decisions(decisions):
    """Make ``supersedes`` and ``superseded_by`` symmetric across the set of decisions.

    Starts again from what each file states, so a link inferred from a record that was later deleted disappears.
    """
    by_id = {d.id: d for d in decisions}
    for d in decisions:
        d.supersedes, d.superseded_by = list(d.written[0]), list(d.written[1])
    for d in decisions:
        for other in d.superseded_by:
            if other in by_id and d.id not in by_id[other].supersedes:
                by_id[other].supersedes.append(d.id)
        for other in d.supersedes:
            if other in by_id and d.id not in by_id[other].superseded_by:
                by_id[other].superseded_by.append(d.id)


# ---------------------------------------------------------------------------------------------------- glossary

_LABELS = {
    "means": ("means", "meaning", "definition", "definicion", "significa", "significado"),
    "not": ("not", "is not", "no es", "not to be confused with", "no confundir con"),
    "avoid": ("avoid", "avoid using", "do not use", "don't use", "synonyms to avoid", "evitar", "no usar"),
    "in_code": ("in the code", "in code", "code", "en el codigo", "codigo"),
    "decided": ("decided", "decidido", "source", "fuente"),
}
_LABEL_OF = {name: key for key, names in _LABELS.items() for name in names}
_LABEL_LINE = re.compile(r"^\s*(?:[-*]\s+)?\*\*([^*]+?)\*\*\s*:?\s*(.*)$")
_BOLD_ITEM = re.compile(r"^\s*[-*]\s+\*\*([^*]+?)\*\*\s*[:—–-]\s*(.+)$")
_TABLE_COLUMNS = {
    "term": ("term", "termino", "concept", "concepto", "word", "palabra", "name", "nombre"),
    "means": ("definition", "meaning", "means", "definicion", "significado", "description", "descripcion"),
    "avoid": ("avoid", "evitar", "synonyms to avoid", "avoided", "do not use", "no usar"),
    "not": ("not", "is not", "no es"),
    "in_code": ("in the code", "code", "codigo", "en el codigo"),
}
_NOTHING = {"", "none", "n/a", "-", "—", "nothing", "nada", "ninguna", "ninguno"}


@dataclass
class Term:
    term: str
    area: str
    means: str
    not_: str
    avoid: list            # the words, as written
    avoid_text: str        # the whole "Avoid" field, reasons included
    in_code: str
    decided: str
    path: str
    start: int
    end: int


def _label(raw):
    return _LABEL_OF.get(fold(raw).strip().rstrip(":").strip())


def _split_outside_parens(text, separators=",;"):
    parts, depth, current = [], 0, []
    for ch in text:
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth = max(0, depth - 1)
        if ch in separators and depth == 0:
            parts.append("".join(current))
            current = []
        else:
            current.append(ch)
    parts.append("".join(current))
    return parts


def avoided_words(raw):
    """``"*client* (the API consumer), user — too vague; purchase"`` -> ``["client", "user", "purchase"]``."""
    out = []
    for part in _split_outside_parens(raw):
        part = re.sub(r"\([^)]*\)", " ", part)
        part = re.split(r"\s[—–-]\s|:\s|\s(?:because|as it|since|porque|ya que)\s", part, maxsplit=1)[0]
        word = plain(part).strip(" .\"'“”‘’«»")
        if fold(word) not in _NOTHING and word not in out:
            out.append(word)
    return out


def _labeled_fields(lines, start, end):
    fields, current = {}, None
    for j in range(start, end + 1):
        line = lines[j - 1]
        found = _LABEL_LINE.match(line)
        key = _label(found.group(1)) if found else None
        if key:
            current = key
            fields[key] = found.group(2).strip()
        elif not line.strip():
            current = None
        elif current:
            fields[current] = (fields[current] + " " + line.strip()).strip()
    return fields


def _table_terms(rel_path, lines, section, area):
    out, j = [], section.start
    while j < section.end:
        header, separator = lines[j - 1], lines[j] if j < len(lines) else ""
        if header.strip().startswith("|") and re.match(r"^\s*\|?[\s:|-]+\|[\s:|-]*$", separator):
            cells = [fold(plain(c)) for c in header.strip().strip("|").split("|")]
            columns = {key: cells.index(name) for key, names in _TABLE_COLUMNS.items()
                       for name in names if name in cells}
            j += 2
            while j <= section.end and lines[j - 1].strip().startswith("|"):
                row = [plain(c) for c in lines[j - 1].strip().strip("|").split("|")]
                cell = lambda key: row[columns[key]] if key in columns and columns[key] < len(row) else ""  # noqa
                if "term" in columns and cell("term"):
                    out.append(Term(cell("term"), area, cell("means"), cell("not"), avoided_words(cell("avoid")),
                                    cell("avoid"), cell("in_code"), "", rel_path, j, j))
                j += 1
        else:
            j += 1
    return out


def _area(section):
    parent = section.parent
    return parent.title if parent is not None and parent.level >= 2 else ""


def _has_list_or_table(lines, section):
    return any(_BOLD_ITEM.match(lines[j - 1]) or lines[j - 1].strip().startswith("|")
               for j in range(section.body_start, section.end + 1))


def parse_glossary(rel_path, lines, file_sections):
    """The entries of a glossary file, in file order."""
    entries, labeled = [], set()
    for section in file_sections:
        if section.level < 2:
            continue
        fields = _labeled_fields(lines, section.body_start, section.end)
        if fields:
            labeled.add(section.start)
            avoid_text = fields.get("avoid", "")
            entries.append(Term(section.title, _area(section), fields.get("means", ""), fields.get("not", ""),
                                avoided_words(avoid_text), avoid_text, fields.get("in_code", ""),
                                fields.get("decided", ""), rel_path, section.start,
                                last_content_line(lines, section.start, section.end)))
    if not entries:
        # "### Term" followed by a plain definition: the deepest headings with prose under them are the entries.
        prose = [s for s in file_sections if s.level >= 2 and not _has_list_or_table(lines, s)
                 and text_of(lines, s.body_start, s.end).strip()]
        deepest = max((s.level for s in prose), default=0)
        for section in prose:
            if section.level == deepest:
                body = " ".join(text_of(lines, section.body_start, section.end).split())
                entries.append(Term(section.title, _area(section), body, "", [], "", "", "", rel_path,
                                    section.start, last_content_line(lines, section.start, section.end)))
    for section in file_sections:
        if section.start in labeled:
            continue
        area = section.title if section.level >= 2 else ""
        entries += _table_terms(rel_path, lines, section, area)
        for j in range(section.body_start, section.end + 1):
            found = _BOLD_ITEM.match(lines[j - 1])
            if found and not _label(found.group(1)):
                entries.append(Term(plain(found.group(1)), area, plain(found.group(2)), "", [], "", "", "",
                                    rel_path, j, j))
    return entries


# --------------------------------------------------------------------------------------------------- changelog

_RELEASE = re.compile(r"^\[?\s*(unreleased|v?\d+(?:\.\d+)+(?:[-+][\w.]+)?)\s*\]?", re.IGNORECASE)


@dataclass
class Release:
    version: str           # "Unreleased" or the version as written, without a leading "v"
    date: str
    path: str
    start: int
    end: int
    text: str


def parse_changelog(rel_path, lines, file_sections):
    """Releases, in file order (newest first in a conventional changelog)."""
    releases = []
    for section in file_sections:
        found = _RELEASE.match(section.title)
        if not found or section.level < 1:
            continue
        if releases and section.start <= releases[-1].end:
            continue  # a version-like heading inside a release we already have
        version = found.group(1)
        version = "Unreleased" if version.lower() == "unreleased" else version.lstrip("vV")
        date = _ISO_DATE.search(section.title)
        end = last_content_line(lines, section.start, section.subtree_end)
        releases.append(Release(version, date.group(1) if date else "", rel_path, section.start, end,
                                text_of(lines, section.start, end)))
    return releases


def version_key(version):
    """``"1.10.0"`` -> ``(1, 10, 0)``; None when the version is not purely numeric dotted parts."""
    parts = re.split(r"[-+]", version.lstrip("vV"), maxsplit=1)[0].split(".")
    return tuple(int(p) for p in parts) if all(p.isdigit() for p in parts) else None


# ------------------------------------------------------------------------------------------------------- rules

_ITEM = re.compile(r"^(\s*)([-*+]|\d+[.)])\s+")


@dataclass
class Rule:
    text: str
    heading: tuple
    start: int
    end: int


@dataclass
class RuleFile:
    path: str
    scope: str             # "" = the whole project; a folder; or "paths: <globs>" from front matter
    globs: list
    rules: list

    def applies_to(self, rel_path):
        if self.globs:
            return any(fnmatch.fnmatch(rel_path, g) or fnmatch.fnmatch(rel_path, g.replace("**/", ""))
                       for g in self.globs)
        return not self.scope or rel_path == self.scope or rel_path.startswith(self.scope + "/")


def _scope_of(rel_path):
    folder = os.path.dirname(rel_path).replace("\\", "/")
    if folder in ("", ".claude", ".github", "docs") or folder.startswith(".claude/rules"):
        return ""
    return folder


def _rule_spans(lines, section):
    """(start, end) of each top-level list item, paragraph or fenced block of a section."""
    spans, current, in_fence = [], None, False
    for j in range(section.body_start, section.end + 1):
        line = lines[j - 1]
        fence = re.match(r"^\s*(```|~~~)", line)
        if fence or in_fence:
            in_fence = in_fence != bool(fence)
            current = current or [j, j]
            current[1] = j
        elif not line.strip():
            if current:
                spans.append(current)
            current = None
        elif (item := _ITEM.match(line)) and len(item.group(1)) < 2:
            if current:
                spans.append(current)
            current = [j, j]
        elif current:
            current[1] = j
        else:
            current = [j, j]
    if current:
        spans.append(current)
    return spans


def parse_rules(rel_path, lines, meta, file_sections):
    """Every top-level list item, paragraph and code block of a rules file, with its heading path and lines."""
    globs = meta.get("paths") or []
    if isinstance(globs, str):
        globs = [g.strip().strip("'\"") for g in globs.strip("[]").split(",") if g.strip()]
    rules = []
    for section in file_sections:
        for start, end in _rule_spans(lines, section):
            first_line, *rest = _ITEM.sub("", text_of(lines, start, end), count=1).split("\n")
            # Continuation lines lose the item's indentation, so nested items stay readable when re-indented.
            text = "\n".join([first_line.strip()] + (textwrap.dedent("\n".join(rest)).split("\n") if rest else []))
            text = text.strip()
            if text:
                rules.append(Rule(text, section.path, start, end))
    scope = "paths: " + ", ".join(globs) if globs else _scope_of(rel_path)
    return RuleFile(rel_path, scope, globs, rules)
