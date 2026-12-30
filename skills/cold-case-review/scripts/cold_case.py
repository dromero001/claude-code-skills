"""Check a case file against the repository and turn it into a PDF and a Markdown file for human reviewers.

    python cold_case.py check case.json --repo .
    python cold_case.py build case.json --repo . --out DIR        # checks first; writes DIR/<name>.md, .html and .pdf

The case file (format: see SKILL.md) never contains code. It names a file and its lines, and this script reads
them from the commit under review, so the code in the report is the code in the repository. In the same way, a motive
marked "documented" and a deviation from the specification must quote their source, and the quote has to be there, word
for word. Whatever fails is an error and nothing is written.

The PDF is printed by an installed Chrome, Edge or Chromium (or the one in $COLD_CASE_BROWSER). Without a browser the
Markdown and the HTML are still written and the exit code says so. Python 3 standard library only; no network.

Exit codes: 0 done, 1 the case file does not hold up, 2 wrong usage or git failed, 3 written, but without PDF.
"""

from __future__ import annotations

import argparse
import datetime
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unicodedata
from pathlib import Path

MAX_DECISIONS = {"change": 8, "application": 12}
MAX_OTHERS = 6  # departures, and risks
MAX_LINES = 16
MIN_QUOTE = 12
MAX_COMMENT = 65_000  # GitHub refuses comments over 65,536 characters
MOTIVES = ("documented", "inferred", "unknown")
CONTESTED = ("departs", "costly", "alternative", "sensitive")
DEVIATIONS = ("missing", "partial", "different", "extra")
SEVERITIES = ("high", "medium", "low")

TEXT = {
    "en": {
        "file": "Case file", "case": "The case", "asked": "What was asked", "first": "Look at this first",
        "decisions": "The evidence: decisions in the code", "motive": "Motive", "alternative": "The alternative",
        "consequence": "What follows from it", "deviations": "Contradictions: departures from what was asked",
        "risks": "Dangers: what could go wrong", "questions": "Questions for the author",
        "unchecked": "Not examined", "sources": "Sources", "scenario": "How it happens", "mitigation": "What would avoid it",
        "found": "In the code", "documented": "Documented", "inferred": "Inferred", "unknown": "Unknown",
        "documented_": "the reason is written down, and quoted here", "inferred_": "the code suggests it; nobody wrote it",
        "unknown_": "nothing explains it: ask the author",
        "departs": "departs from the usual", "costly": "costly to undo", "alternative_": "a reviewer could defend another way",
        "sensitive": "security, money or personal data", "missing": "Missing", "partial": "Partly done",
        "different": "Done differently", "extra": "Not asked for", "high": "High", "medium": "Medium", "low": "Low",
        "none_dev": "None found.", "no_spec": "There was no specification to compare with, so departures could not be judged.",
        "none_risk": "None found worth a reviewer's time.", "change": "Change", "application": "Application",
        "commit": "Commit", "base": "compared with", "before": "before the change", "count_dec": "decisions",
        "count_dev": "departures", "count_risk": "risks", "count_q": "questions",
        "foot": "Drafted with AI for human reviewers. It gives no verdict. The code and the quotes were read from the commit and "
                "the sources above by a script; the explanations were not checked that way.",
        "page": "Page", "seen": "shown above", "masked": "Something that looks like a secret has been hidden.",
    },
    "es": {
        "file": "Expediente", "case": "El caso", "asked": "Qué se pedía", "first": "Mira esto primero",
        "decisions": "Las pruebas: decisiones que se ven en el código", "motive": "Motivo", "alternative": "La alternativa",
        "consequence": "Qué implica", "deviations": "Contradicciones: desvíos de lo que se pedía",
        "risks": "Peligros: qué puede salir mal", "questions": "Preguntas para el autor",
        "unchecked": "Lo que no se ha mirado", "sources": "Fuentes", "scenario": "Cómo ocurre", "mitigation": "Qué lo evitaría",
        "found": "En el código", "documented": "Documentado", "inferred": "Deducido", "unknown": "Sin determinar",
        "documented_": "el motivo está escrito, y se cita aquí", "inferred_": "lo sugiere el código; nadie lo ha escrito",
        "unknown_": "nada lo explica: hay que preguntar al autor",
        "departs": "se aparta de lo habitual", "costly": "cara de deshacer", "alternative_": "otro revisor podría defender otra opción",
        "sensitive": "seguridad, dinero o datos personales", "missing": "Falta", "partial": "Hecho en parte",
        "different": "Hecho de otra forma", "extra": "No se pedía", "high": "Alto", "medium": "Medio", "low": "Bajo",
        "none_dev": "No se ha encontrado ninguno.",
        "no_spec": "No había especificación con la que comparar, así que no se han podido juzgar los desvíos.",
        "none_risk": "Ninguno que merezca el tiempo de un revisor.", "change": "Cambio", "application": "Aplicación",
        "commit": "Commit", "base": "comparado con", "before": "antes del cambio", "count_dec": "decisiones",
        "count_dev": "desvíos", "count_risk": "riesgos", "count_q": "preguntas",
        "foot": "Borrador hecho con IA para revisores humanos. No da veredicto. Un programa ha leído el código y las citas "
                "del commit y de las fuentes de arriba; las explicaciones no se han comprobado así.",
        "page": "Página", "seen": "ya se ha visto arriba", "masked": "Se ha ocultado algo que parece un secreto.",
    },
}

SECRETS = [
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)"),
    re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b|\bgithub_pat_\w{20,}\b|\bglpat-[\w-]{16,}|\bsk-[\w-]{20,}|\bxox[abprs]-[\w-]{10,}"),
    re.compile(r"\beyJ[\w-]{10,}\.[\w-]{10,}\.[\w-]{10,}"),
    re.compile(r"(?i)(?<=://)[^\s/:@]+:[^\s/@]+(?=@)"),
]
ASSIGNED = re.compile(r"""(?i)((?:passw(?:or)?d|secret|token|api[_-]?key)\w*["']?\s*[:=]\s*["'])([^"'${}\s]{8,})(["'])""")


class CaseError(Exception):
    """Wrong usage, or git could not answer."""


def mask(text: str) -> str:
    for pattern in SECRETS:
        text = pattern.sub("••••••", text)
    return ASSIGNED.sub(r"\1••••••\3", text)


def flat(text: str) -> str:
    """Text as compared for quotes: without Markdown marks, line breaks or typographic quotes."""
    text = text.translate(str.maketrans({"“": '"', "”": '"', "’": "'", "‘": "'", " ": " "}))
    text = re.sub(r"(?m)^\s*(?:>|//+|/?\*+/?|#+|--)\s?", " ", text)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    return re.sub(r"\s+", " ", re.sub(r"[*`]|(?<!\w)_|_(?!\w)", "", text)).strip().lower()


class Repo:
    def __init__(self, path: str):
        self.path = path
        self._files: dict[tuple[str, str], str | None] = {}

    def git(self, *args: str, ok_to_fail: bool = False) -> str | None:
        done = subprocess.run(["git", "-C", self.path, "-c", "core.quotepath=false", *args], capture_output=True)
        if done.returncode:
            if ok_to_fail:
                return None
            raise CaseError("git %s: %s" % (args[0], done.stderr.decode("utf-8", "replace").strip()))
        return done.stdout.decode("utf-8", "replace")

    def commit(self, rev: str) -> str:
        found = self.git("rev-parse", "--verify", "--quiet", "--end-of-options", str(rev) + "^{commit}", ok_to_fail=True)
        if not found:
            raise CaseError("there is no commit %r in %s (fetch it first?)" % (rev, self.path))
        return found.strip()

    def file(self, commit: str, path: str) -> str | None:
        key = (commit, path)
        if key not in self._files:
            self._files[key] = self.git("cat-file", "blob", "%s:%s" % (commit, path), ok_to_fail=True)
        return self._files[key]

    def changed_lines(self, base: str, head: str) -> dict[str, dict[str, list[tuple[int, int]]]]:
        """For each side, the line ranges the change touches in each file."""
        sides: dict[str, dict[str, list[tuple[int, int]]]] = {"base": {}, "head": {}}
        out = self.git("diff", "-U0", "--no-color", "--no-ext-diff", "--src-prefix=a/", "--dst-prefix=b/", base, head) or ""
        names: dict[str, str | None] = {"base": None, "head": None}
        in_header = False
        for line in out.split("\n"):
            if line.startswith("diff --git "):
                in_header = True
            elif in_header and line.startswith(("--- ", "+++ ")):
                name = line[4:].rstrip("\t\r")
                names["base" if line[0] == "-" else "head"] = None if name == "/dev/null" else name[2:]
            else:
                hunk = re.match(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", line)
                if hunk:
                    in_header = False
                    for side, start, count in (("base", hunk[1], hunk[2]), ("head", hunk[3], hunk[4])):
                        size = 1 if count is None else int(count)
                        if size and names[side]:
                            sides[side].setdefault(names[side], []).append((int(start), int(start) + size - 1))
        return sides


def as_lines(value: object) -> tuple[int, int] | None:
    match = re.fullmatch(r"\s*(\d+)\s*(?:-\s*(\d+)\s*)?", str(value))
    if not match:
        return None
    start, end = int(match[1]), int(match[2] or match[1])
    return (start, end) if 1 <= start <= end else None


class Case:
    """The case file, resolved against the repository. `errors` empty means every quote and line is real."""

    def __init__(self, data: dict, repo: Repo, folder: Path):
        self.data, self.repo, self.folder = data, repo, folder
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.kind = data.get("kind", "change")
        self.lang = data.get("lang", "en")
        if self.kind not in MAX_DECISIONS:
            raise CaseError('"kind" is "change" or "application"')
        if self.lang not in TEXT:
            raise CaseError('"lang" is one of: ' + ", ".join(TEXT))
        for key in ("sources", "decisions", "deviations", "risks", "questions", "look_first", "not_examined"):
            if not isinstance(data.setdefault(key, []), list):
                raise CaseError('"%s" is a list' % key)
        for key in ("sources", "decisions", "deviations", "risks"):
            if not all(isinstance(item, dict) for item in data[key]):
                raise CaseError('every item of "%s" is an object' % key)
        self.head = repo.commit(data.get("head", "HEAD"))
        self.base = None
        self.changed: dict[str, dict[str, list[tuple[int, int]]]] = {"base": {}, "head": {}}
        if self.kind == "change":
            if not data.get("base"):
                raise CaseError('a change needs "base"')
            wanted = repo.commit(data["base"])
            self.base = (repo.git("merge-base", wanted, self.head, ok_to_fail=True) or wanted).strip()
            self.changed = repo.changed_lines(self.base, self.head)
        self.texts = self._read_sources()
        self._check()

    # --- sources and quotes ---

    def _read_sources(self) -> dict[str, str]:
        texts: dict[str, str] = {}
        for n, source in enumerate(self.data["sources"], 1):
            name = str(source.get("id") or "")
            if not name or name in texts:
                self.errors.append("source %d: needs an id of its own" % n)
                continue
            text = None
            if source.get("path"):
                text = self.repo.file(self.head, str(source["path"]))
            elif source.get("commit"):
                text = self.repo.git("log", "-1", "--format=%B", self.repo.commit(source["commit"]))
            elif source.get("file"):
                try:
                    text = (self.folder / str(source["file"])).read_text(encoding="utf-8-sig", errors="replace")
                except OSError:
                    text = None
            if text is None:
                self.errors.append('source %s: cannot be read (give a "path" in the commit, a "commit" or a local "file")' % name)
            texts[name] = flat(text or "")
        return texts

    def _quote(self, where: str, item: dict) -> None:
        name, quote = str(item.get("source") or ""), flat(str(item.get("quote") or ""))
        if name not in self.texts:
            self.errors.append("%s: its source %r is not in the list of sources" % (where, name))
        elif len(quote) < MIN_QUOTE:
            self.errors.append("%s: needs a quote of at least %d characters" % (where, MIN_QUOTE))
        elif not all(piece.strip() in self.texts[name] for piece in re.split(r"\[?(?:…|\.\.\.)\]?", quote) if piece.strip()):
            self.errors.append("%s: the quote is not in source %s" % (where, name))

    # --- evidence ---

    def _evidence(self, where: str, item: dict, needed: bool, in_change: bool) -> None:
        pieces = item.get("evidence") or []
        if not isinstance(pieces, list) or not all(isinstance(piece, dict) for piece in pieces):
            self.errors.append('%s: "evidence" is a list of {"file", "lines"}' % where)
            item["evidence"] = []
            return
        if needed and not pieces:
            self.errors.append("%s: no evidence in the code" % where)
        touches = False
        for piece in pieces:
            path, side = str(piece.get("file") or "").replace("\\", "/"), piece.get("side", "head")
            place = "%s: %s:%s" % (where, path, piece.get("lines"))
            commit = {"head": self.head, "base": self.base}.get(side)
            lines = as_lines(piece.get("lines"))
            text = self.repo.file(commit, path) if commit and path else None
            if text is None:
                self.errors.append("%s: that file is not in the commit" % place)
                continue
            rows = text.splitlines()
            if lines is None or lines[1] > len(rows):
                self.errors.append("%s: those lines do not exist (the file has %d)" % (place, len(rows)))
                continue
            if lines[1] - lines[0] + 1 > MAX_LINES:
                self.errors.append("%s: more than %d lines; choose the ones that show it" % (place, MAX_LINES))
                continue
            code = [row.expandtabs(4).rstrip() for row in rows[lines[0] - 1:lines[1]]]
            if not any(code):
                self.errors.append("%s: those lines are blank" % place)
                continue
            while not code[0]:
                code, lines = code[1:], (lines[0] + 1, lines[1])
            while not code[-1]:
                code, lines = code[:-1], (lines[0], lines[1] - 1)
            indent = min(len(row) - len(row.lstrip()) for row in code if row)
            piece.update(_code="\n".join(row[indent:] for row in code), _path=path, _lines=lines, _side=side, _commit=commit)
            touches = touches or any(a <= lines[1] and lines[0] <= b for a, b in self.changed[side].get(path, []))
        if in_change and self.kind == "change" and pieces and not touches:
            self.errors.append("%s: none of its evidence is in the lines this change touches" % where)

    # --- everything together ---

    def _needs(self, where: str, item: dict, *keys: str) -> None:
        for key in keys:
            if not str(item.get(key) or "").strip():
                self.errors.append('%s: "%s" is empty' % (where, key))

    def _one_of(self, where: str, value: object, allowed: tuple[str, ...]) -> None:
        if value not in allowed:
            self.errors.append("%s: %r is not one of %s" % (where, value, ", ".join(allowed)))

    def _check(self) -> None:
        data = self.data
        self._needs("case", data, "title", "summary")
        if not data["decisions"]:
            self.errors.append("case: no decisions")
        limit = MAX_DECISIONS[self.kind]
        if len(data["decisions"]) > limit:
            self.errors.append("case: %d decisions; a reader takes in %d at most, keep the ones that matter" % (len(data["decisions"]), limit))
        for n, item in enumerate(data["decisions"], 1):
            where = "decision %d" % n
            self._needs(where, item, "title", "what", "alternative", "consequence")
            self._evidence(where, item, needed=True, in_change=True)
            motive = item.get("motive")
            if not isinstance(motive, dict):
                self.errors.append('%s: "motive" is an object with a "status"' % where)
                item["motive"] = {"status": "unknown"}
                continue
            self._one_of(where + " motive", motive.get("status"), MOTIVES)
            if motive.get("status") == "documented":
                self._quote(where + " motive", motive)
            elif motive.get("status") == "inferred":
                self._needs(where + " motive", motive, "text")
            for reason in item.setdefault("contested", []):
                self._one_of(where + " contested", reason, CONTESTED)
        for key in ("deviations", "risks"):
            if len(data[key]) > MAX_OTHERS:
                self.errors.append('case: %d "%s"; keep the %d that people would want to discuss' % (len(data[key]), key, MAX_OTHERS))
        if data["deviations"] and not data["sources"]:
            self.errors.append("case: there are deviations but no source to deviate from")
        for n, item in enumerate(data["deviations"], 1):
            where = "deviation %d" % n
            self._needs(where, item, "title", "found")
            self._one_of(where, item.get("status"), DEVIATIONS)
            if item.get("status") != "extra":
                self._quote(where, item)
            self._evidence(where, item, needed=item.get("status") != "missing", in_change=False)
        for n, item in enumerate(data["risks"], 1):
            where = "risk %d" % n
            self._needs(where, item, "title", "scenario", "mitigation")
            self._one_of(where, item.get("severity"), SEVERITIES)
            self._evidence(where, item, needed=True, in_change=False)
        data["risks"].sort(key=lambda r: SEVERITIES.index(r["severity"]) if r.get("severity") in SEVERITIES else 9)
        asked = " ".join(map(str, data["questions"]))
        unknown = [n for n, d in enumerate(data["decisions"], 1) if d["motive"].get("status") == "unknown"]
        if unknown and not asked.strip():
            self.errors.append("decisions %s have no known motive and there is no question for the author" % ", ".join(map(str, unknown)))
        if not data["not_examined"]:
            self.warnings.append('"not_examined" is empty: say what was left out, or that nothing was')
        if len(data["look_first"]) > 3:
            self.errors.append('"look_first" has more than three points')

    def link(self, piece: dict) -> str | None:
        url = str(self.data.get("url") or "").rstrip("/")
        if not url.startswith("https://"):
            return None
        start, end = piece["_lines"]
        path = "/".join(re.sub(r"[^\w.~/-]", lambda m: "".join("%%%02X" % b for b in m[0].encode()), part) for part in piece["_path"].split("/"))
        if self.data.get("forge") == "gitlab" or "gitlab" in url.split("/")[2]:
            return "%s/-/blob/%s/%s#L%d-%d" % (url, piece["_commit"], path, start, end)
        return "%s/blob/%s/%s#L%d-L%d" % (url, piece["_commit"], path, start, end)


# --- writing -------------------------------------------------------------------------------------------------------

LANGUAGE = {"py": "python", "kt": "kotlin", "kts": "kotlin", "java": "java", "ts": "ts", "tsx": "tsx", "js": "js", "jsx": "jsx", "cs": "csharp",
            "go": "go", "rs": "rust", "rb": "ruby", "php": "php", "sql": "sql", "yml": "yaml", "yaml": "yaml", "json": "json", "xml": "xml",
            "sh": "bash", "ps1": "powershell", "css": "css", "html": "html", "swift": "swift", "c": "c", "cpp": "cpp", "h": "c"}


def counts(case: Case) -> list[tuple[int, str]]:
    d, t = case.data, TEXT[case.lang]
    return [(len(d["decisions"]), t["count_dec"]), (len(d["deviations"]), t["count_dev"]), (len(d["risks"]), t["count_risk"]),
            (len(d["questions"]), t["count_q"])]


def source_label(case: Case, name: str) -> str:
    return next((str(s.get("label") or name) for s in case.data["sources"] if str(s.get("id")) == str(name)), str(name))


def where_text(case: Case, piece: dict) -> str:
    start, end = piece["_lines"]
    place = "%s:%s" % (piece["_path"], start if start == end else "%d-%d" % (start, end))
    return place + (" (%s)" % TEXT[case.lang]["before"] if piece["_side"] == "base" else "")


def to_markdown(case: Case) -> str:
    d, t, out = case.data, TEXT[case.lang], []
    shown: set[str] = set()

    def inline(value: object) -> str:
        return re.sub(r"\s*\n\s*", " ", mask(str(value))).strip()

    def show(item: dict) -> None:
        for piece in item.get("evidence") or []:
            place, link = where_text(case, piece), case.link(piece)
            name = "[`%s`](%s)" % (place, link) if link else "`%s`" % place
            if place in shown:
                out.extend(["%s (%s)" % (name, t["seen"]), ""])
                continue
            shown.add(place)
            out.append(name)
            code = mask(piece["_code"])
            fence = "`" * max(3, 1 + max((len(run) for run in re.findall(r"`+", code)), default=0))
            out.extend(["", fence + LANGUAGE.get(piece["_path"].rsplit(".", 1)[-1].lower(), ""), code, fence, ""])

    out += ["# %s: %s" % (t["file"], inline(d["title"])), ""]
    line = "%s `%s`" % (t["commit"], case.head[:10])
    if case.base:
        line += ", %s `%s`" % (t["base"], case.base[:10])
    out += [line + " · " + " · ".join("**%d** %s" % c for c in counts(case)), "", "## " + t["case"], "", mask(d["summary"]).strip(), ""]
    if d["look_first"]:
        out += ["**%s**" % t["first"], ""] + ["%d. %s" % (n, inline(x)) for n, x in enumerate(d["look_first"], 1)] + [""]
    out += ["## " + t["decisions"], ""]
    for n, item in enumerate(d["decisions"], 1):
        out += ["### %d. %s" % (n, inline(item["title"])), "", inline(item["what"]), ""]
        show(item)
        motive = item["motive"]
        out.append("- **%s · %s:** %s" % (t["motive"], t[motive["status"]], inline(motive.get("text") or t[motive["status"] + "_"])))
        if motive["status"] == "documented":
            out.append("  > %s\n  > — %s" % (inline(motive["quote"]), inline(source_label(case, motive["source"]))))
        out += ["- **%s:** %s" % (t["alternative"], inline(item["alternative"])), "- **%s:** %s" % (t["consequence"], inline(item["consequence"]))]
        if item["contested"]:
            out.append("- ⚖️ " + "; ".join(t["alternative_" if c == "alternative" else c] for c in item["contested"]))
        out.append("")
    out += ["## " + t["deviations"], ""]
    if not d["sources"]:
        out += [t["no_spec"], ""]
    elif not d["deviations"]:
        out += [t["none_dev"], ""]
    for n, item in enumerate(d["deviations"], 1):
        out += ["### %d. %s: %s" % (n, t[item["status"]], inline(item["title"])), ""]
        if item.get("quote"):
            out += ["> %s\n> — %s" % (inline(item["quote"]), inline(source_label(case, item.get("source", "")))), ""]
        out += ["**%s:** %s" % (t["found"], inline(item["found"])), ""]
        show(item)
    out += ["## " + t["risks"], ""] + ([] if d["risks"] else [t["none_risk"], ""])
    for n, item in enumerate(d["risks"], 1):
        out += ["### %d. %s: %s" % (n, t[item["severity"]], inline(item["title"])), "", "- **%s:** %s" % (t["scenario"], inline(item["scenario"])),
                "- **%s:** %s" % (t["mitigation"], inline(item["mitigation"])), ""]
        show(item)
    for key, name in (("questions", "questions"), ("not_examined", "unchecked")):
        if d[key]:
            out += ["## " + t[name], ""] + ["%d. %s" % (n, inline(x)) for n, x in enumerate(d[key], 1)] + [""]
    if d["sources"]:
        out += ["## " + t["sources"], ""]
        for source in d["sources"]:
            label, url = inline(source.get("label") or source["id"]), str(source.get("url") or "")
            out.append("- " + ("[%s](%s)" % (label, url) if url.startswith("https://") else label))
        out.append("")
    return "\n".join(out + ["---", "", "_%s_" % t["foot"], ""])


CSS = """
@page { size: A4; margin: 13mm 15mm 15mm; @bottom-right { content: "PAGE " counter(page) " / " counter(pages); font: 8pt sans-serif; color: #666 }
        @bottom-left { content: "TITLE"; font: 8pt sans-serif; color: #666 } }
* { box-sizing: border-box } html { -webkit-print-color-adjust: exact; print-color-adjust: exact }
body { font: 9.3pt/1.38 "Segoe UI", "Helvetica Neue", Arial, sans-serif; color: #1b1f24; margin: 0 auto; max-width: 179mm }
a { color: #0b4a7a; text-decoration: none } p { margin: 0 0 4pt }
.top { border-top: 5pt solid #1f3044; padding-top: 9pt } .kicker { font: 700 8.5pt/1 Consolas, Menlo, monospace; letter-spacing: 1.6pt; color: #9a3412; text-transform: uppercase }
h1 { font: 700 20pt/1.2 Georgia, serif; margin: 6pt 0 5pt } .meta { font-size: 8.5pt; color: #555 }
.counts { display: flex; gap: 7pt; margin: 8pt 0 } .counts div { flex: 1; border: .8pt solid #cfd6dd; border-radius: 3pt; padding: 5pt 8pt; font-size: 8.5pt; color: #555 }
.counts b { display: block; font: 700 17pt/1.1 Georgia, serif; color: #1f3044 }
h2 { font: 700 13pt/1.25 Georgia, serif; color: #1f3044; border-bottom: 1.2pt solid #1f3044; padding-bottom: 3pt; margin: 10pt 0 5pt; break-after: avoid }
h3 { font-size: 10.2pt; line-height: 1.3; margin: 0 0 2.5pt; break-after: avoid }
.first { background: #fdf5e6; border-left: 3pt solid #c77700; padding: 7pt 10pt; margin: 8pt 0; break-inside: avoid } .first ol { margin: 3pt 0 0; padding-left: 15pt }
.item { border-left: 2pt solid #cfd6dd; padding: 1pt 0 1pt 10pt; margin: 0 0 9pt } .n { color: #9a3412; font-family: Georgia, serif }
.code { break-inside: avoid; margin: 3pt 0 5pt; border: .8pt solid #d8dee4; border-radius: 3pt; overflow: hidden }
.code div { font: 7.6pt/1.3 Consolas, Menlo, monospace; background: #eef2f5; padding: 3pt 7pt; overflow-wrap: anywhere }
pre { margin: 0; padding: 3.5pt 7pt; font: 7.4pt/1.34 Consolas, Menlo, monospace; white-space: pre-wrap; overflow-wrap: anywhere; background: #fafbfc }
pre i { font-style: normal; color: #98a2ad; user-select: none }
.row { margin: 0 0 2.5pt; break-inside: avoid } .row > b { color: #1f3044 }
blockquote { margin: 2pt 0 4pt; padding: 2pt 0 2pt 9pt; border-left: 2pt solid #2f7d4f; font-style: italic; break-inside: avoid } blockquote span { font-style: normal; font-size: 8.5pt; color: #555; display: block }
.tag { display: inline-block; font-size: 7.8pt; font-weight: 700; line-height: 1; padding: 2.2pt 5pt; border-radius: 2pt; border: .9pt solid; white-space: nowrap }
.documented, .low { color: #1e6b3c } .inferred, .medium, .partial, .different { color: #925500 } .unknown, .high, .missing { color: #a11d1d } .extra { color: #4b3b8f }
.contested { font-size: 8.5pt; color: #4b3b8f } ol, ul { margin: 0 0 6pt; padding-left: 16pt } li { margin-bottom: 1.5pt }
.legend { font-size: 8.5pt; color: #444; margin-bottom: 9pt } .legend > span { display: block; margin-bottom: 2.5pt } .keep { break-inside: avoid } .seen { font: 7.8pt/1.4 Consolas, Menlo, monospace; overflow-wrap: anywhere } .foot { margin-top: 8pt; padding-top: 4pt; border-top: .8pt solid #cfd6dd; font-size: 8pt; color: #555 }
"""


def to_html(case: Case) -> str:
    d, t, out = case.data, TEXT[case.lang], []
    shown: set[str] = set()

    def esc(value: object) -> str:
        """Escaped, with `code` and **bold** as the only marks."""
        text = html.escape(mask(str(value)).strip())
        text = re.sub(r"`([^`\n]+)`", r"<code>\1</code>", text)
        return re.sub(r"\*\*([^*\n]+)\*\*", r"<b>\1</b>", text)

    def tag(status: str) -> str:
        return '<span class="tag %s">%s</span>' % (status, t[status])

    def link(url: object, inner: str) -> str:
        return '<a href="%s">%s</a>' % (html.escape(str(url), quote=True), inner) if str(url or "").startswith("https://") else inner

    def quote(item: dict) -> str:
        return "<blockquote>%s<span>— %s</span></blockquote>" % (esc(item["quote"]), esc(source_label(case, item.get("source", ""))))

    def row(name: str, text: str) -> str:
        return '<p class="row"><b>%s:</b> %s</p>' % (t[name], text)

    def show(item: dict) -> list[str]:
        blocks = []
        for piece in item.get("evidence") or []:
            place = where_text(case, piece)
            if place in shown:
                blocks.append('<p class="seen">%s (%s)</p>' % (link(case.link(piece), html.escape(place)), t["seen"]))
                continue
            shown.add(place)
            code = mask(piece["_code"]).split("\n")
            width = len(str(piece["_lines"][1]))
            body = "\n".join("<i>%s</i>  %s" % (str(piece["_lines"][0] + k).rjust(width), html.escape(line)) for k, line in enumerate(code))
            blocks.append('<div class="code"><div>%s</div><pre>%s</pre></div>' % (link(case.link(piece), html.escape(place)), body))
        return blocks

    def together(start: str, blocks: list[str]) -> str:
        """The text and the first piece of code on the same page."""
        return '<div class="keep">%s%s</div>%s' % (start, "".join(blocks[:1]), "".join(blocks[1:]))

    def numbered(items: list) -> str:
        return "<ol>%s</ol>" % "".join("<li>%s</li>" % esc(x) for x in items)

    meta = [t[case.kind], "%s %s" % (t["commit"], case.head[:10]) + (", %s %s" % (t["base"], case.base[:10]) if case.base else ""),
            datetime.date.today().isoformat()]
    if d.get("page_url"):
        meta.insert(0, link(d["page_url"], esc(d.get("reference") or d["page_url"])))
    elif d.get("reference"):
        meta.insert(0, esc(d["reference"]))
    out.append('<div class="top"><div class="kicker">%s</div><h1>%s</h1><div class="meta">%s</div></div>' % (t["file"], esc(d["title"]), " · ".join(meta)))
    out.append('<div class="counts">%s</div>' % "".join("<div><b>%d</b>%s</div>" % c for c in counts(case)))
    out.append("<h2>%s</h2>%s" % (t["case"], "".join("<p>%s</p>" % esc(p) for p in re.split(r"\n\s*\n", d["summary"]) if p.strip())))
    if d["look_first"]:
        out.append('<div class="first"><b>%s</b>%s</div>' % (t["first"], numbered(d["look_first"])))
    out.append('<h2>%s</h2><p class="legend">%s</p>' % (t["decisions"], "".join("<span>%s %s</span> " % (tag(m), t[m + "_"]) for m in MOTIVES)))
    for n, item in enumerate(d["decisions"], 1):
        motive = item["motive"]
        start = '<h3><span class="n">%d.</span> %s</h3><p>%s</p>' % (n, esc(item["title"]), esc(item["what"]))
        out.append('<div class="item">' + together(start, show(item)))
        out.append('<p class="row"><b>%s:</b> %s %s</p>' % (t["motive"], tag(motive["status"]), esc(motive.get("text") or "")))
        if motive["status"] == "documented":
            out.append(quote(motive))
        out.append(row("alternative", esc(item["alternative"])) + row("consequence", esc(item["consequence"])))
        if item["contested"]:
            out.append('<p class="contested">⚖ %s</p>' % "; ".join(t["alternative_" if c == "alternative" else c] for c in item["contested"]))
        out.append("</div>")
    out.append("<h2>%s</h2>" % t["deviations"])
    if not d["deviations"]:
        out.append("<p>%s</p>" % t["none_dev" if d["sources"] else "no_spec"])
    for n, item in enumerate(d["deviations"], 1):
        start = '<h3><span class="n">%d.</span> %s %s</h3>%s%s' % (
            n, tag(item["status"]), esc(item["title"]), quote(item) if item.get("quote") else "", row("found", esc(item["found"])))
        out.append('<div class="item">%s</div>' % together(start, show(item)))
    out.append("<h2>%s</h2>" % t["risks"])
    if not d["risks"]:
        out.append("<p>%s</p>" % t["none_risk"])
    for n, item in enumerate(d["risks"], 1):
        start = '<h3><span class="n">%d.</span> %s %s</h3>%s%s' % (
            n, tag(item["severity"]), esc(item["title"]), row("scenario", esc(item["scenario"])), row("mitigation", esc(item["mitigation"])))
        out.append('<div class="item">%s</div>' % together(start, show(item)))
    for key, name in (("questions", "questions"), ("not_examined", "unchecked")):
        if d[key]:
            out.append("<h2>%s</h2>%s" % (t[name], numbered(d[key])))
    if d["sources"]:
        out.append("<h2>%s</h2><p>%s</p>" % (t["sources"], " · ".join(
            link(s.get("url"), esc(s.get("label") or s["id"])) for s in d["sources"])))
    body = "\n".join(out)
    masked = " " + t["masked"] if "••••••" in body else ""
    footer = re.sub(r'[\\"\n<>]', " ", mask(str(d["title"])))[:90]
    css = CSS.replace("PAGE ", t["page"] + " ").replace("TITLE", footer)
    return ('<!doctype html><html lang="%s"><head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" '
            "content=\"default-src 'none'; style-src 'unsafe-inline'\"><title>%s</title><style>%s</style></head><body>%s"
            '<p class="foot">%s%s</p></body></html>') % (case.lang, html.escape(mask(str(d["title"]))), css, body, t["foot"], masked)


def find_browser() -> str | None:
    chosen = os.environ.get("COLD_CASE_BROWSER")
    if chosen:
        return chosen if os.path.isfile(chosen) else shutil.which(chosen)
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge", "chrome", "msedge"):
        if shutil.which(name):
            return shutil.which(name)
    places = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
              "/Applications/Chromium.app/Contents/MacOS/Chromium"]
    for root in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        if os.environ.get(root):
            places += [os.path.join(os.environ[root], *tail) for tail in (("Google", "Chrome", "Application", "chrome.exe"),
                                                                          ("Microsoft", "Edge", "Application", "msedge.exe"))]
    return next((p for p in places if os.path.isfile(p)), None)


def print_pdf(page: Path, pdf: Path, browser: str | None) -> str | None:
    """None when the PDF is there; otherwise, why not."""
    if not browser:
        return "no Chrome, Edge or Chromium found (set COLD_CASE_BROWSER, or open the HTML and print it)"
    with tempfile.TemporaryDirectory(prefix="cold-case-", ignore_cleanup_errors=True) as profile:
        fresh = Path(profile) / "out.pdf"
        order = [browser, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check", "--disable-extensions",
                 "--user-data-dir=" + os.path.join(profile, "p"), "--no-pdf-header-footer", "--print-to-pdf=" + str(fresh), page.resolve().as_uri()]
        if hasattr(os, "geteuid") and os.geteuid() == 0:
            order.insert(1, "--no-sandbox")  # Chrome refuses to start as root (containers) otherwise
        if os.name == "nt":
            order.insert(1, "--do-not-de-elevate")  # as administrator, Chrome starts itself again and leaves before printing
        try:
            subprocess.run(order, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=90)
        except (OSError, subprocess.TimeoutExpired) as error:
            return "the browser did not print it (%s)" % type(error).__name__
        for _ in range(40):  # another process may still be writing it
            if fresh.is_file() and b"%%EOF" in fresh.read_bytes()[-64:]:
                break
            time.sleep(0.25)
        else:
            return "the browser did not write a PDF"
        shutil.copyfile(fresh, pdf)
    return None


def slug(title: str) -> str:
    title = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:60].strip("-") or "case"


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("action", choices=("check", "build"))
    parser.add_argument("case", help="the case file (JSON)")
    parser.add_argument("--repo", default=".", help="the git repository (default: this folder)")
    parser.add_argument("--out", default=".", help="where to write (build)")
    parser.add_argument("--name", help="file name without extension (default: from the title)")
    args = parser.parse_args(argv)
    try:
        source = Path(args.case)
        data = json.loads(source.read_text(encoding="utf-8-sig"))
        if not isinstance(data, dict):
            raise CaseError("the case file is a JSON object")
        case = Case(data, Repo(args.repo), source.resolve().parent)
    except (OSError, ValueError, CaseError) as error:
        print("error: %s" % error, file=sys.stderr)
        return 2
    for text in case.warnings:
        print("warning: " + text)
    if case.errors:
        print("\n".join("error: " + text for text in case.errors))
        print("%d thing(s) do not hold up; nothing written" % len(case.errors))
        return 1
    print("The case holds up: %s." % ", ".join("%d %s" % (n, name) for n, name in counts(case)))
    if args.action == "check":
        return 0
    folder, name = Path(args.out), slug(args.name or str(data["title"]))
    folder.mkdir(parents=True, exist_ok=True)
    markdown, page, pdf = (folder / (name + end) for end in (".md", ".html", ".pdf"))
    text = to_markdown(case)
    markdown.write_text(text, encoding="utf-8", newline="\n")
    page.write_text(to_html(case), encoding="utf-8", newline="\n")
    print("wrote %s\nwrote %s" % (markdown, page))
    if len(text) > MAX_COMMENT:
        print("warning: the Markdown is too long for one pull request comment (%d characters)" % len(text))
    problem = print_pdf(page, pdf, find_browser())
    if problem:
        print("no PDF: " + problem, file=sys.stderr)
        return 3
    print("wrote %s" % pdf)
    return 0


if __name__ == "__main__":
    sys.exit(main())
