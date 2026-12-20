#!/usr/bin/env python3
"""Map a project's existing documentation and report what looks wrong with it.

    python doc_map.py [ROOT]                 # Markdown summary; writes ROOT/.docs-keeper/doc-map.json
    python doc_map.py [ROOT] --json -        # the whole map as JSON on stdout
    python doc_map.py [ROOT] --no-write      # do not touch the cache
    python doc_map.py [ROOT] --external pages.json   # merge pages read from Notion, Confluence… through a connector

Documentation may also live outside the repository. ROOT/.docs-keeper.json lists the sources (identifiers
only, never credentials): `repo`, `notion`, `confluence`, `google-docs`, `wiki`, `url`. Their pages enter the
map from exported snapshot folders (Markdown or HTML) named in the config, and from entry files written by the
agent after reading the pages with whatever connector the session has (ROOT/.docs-keeper/external.json is
always read). A listed source with no pages is reported as not seen.

For every document (READMEs and their language counterparts, docs/, ADRs, changelog, glossary, runbooks,
references, contributing guides, module READMEs) the map records its kind, title and headings, language and
counterparts, the code paths and identifiers it mentions, its links, the files of the project it refers to and
the commit that last changed it. Problems reported: broken relative links and anchors, mentions of paths or
identifiers that no longer exist, documents probably stale (code they refer to changed after them) and language
counterparts that drifted apart. Everything is a hint for a person or an agent to check, never a verdict.

Python 3.10+, standard library only. Works without git (no commits, no staleness).
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys
import unicodedata
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote

CACHE_DIR = ".docs-keeper"
CACHE_FILE = "doc-map.json"
SCHEMA = 1

SKIP_DIRS = {".git", ".hg", ".svn", "node_modules", "build", "dist", "target", "out", "bin", "obj", "venv",
             ".venv", "env", "__pycache__", ".gradle", ".idea", ".vscode", "vendor", ".tox", ".mypy_cache",
             ".pytest_cache", ".next", ".nuxt", "coverage", "site-packages", CACHE_DIR, ".codegraph"}
DOC_EXTS = {".md", ".markdown", ".rst", ".adoc", ".asciidoc"}
TEXT_DOC_NAMES = {"readme", "leeme", "changelog", "changes", "history", "news", "contributing", "install"}
NOT_DOCS = {"license", "licence", "copying", "notice", "third_party", "third-party", "authors", "codeowners"}
BINARY_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".ico", ".svg", ".webp", ".pdf", ".zip", ".gz", ".jar", ".class",
               ".exe", ".dll", ".so", ".dylib", ".woff", ".woff2", ".ttf", ".otf", ".mp4", ".mp3", ".db",
               ".sqlite", ".lock", ".bin", ".apk", ".aab", ".keystore", ".jks", ".p12", ".pyc", ".msi"}
PATH_EXTS = {"py", "kt", "kts", "java", "ts", "tsx", "js", "jsx", "mjs", "cjs", "go", "rs", "cs", "rb", "php",
             "swift", "scala", "c", "h", "cpp", "hpp", "md", "rst", "json", "yaml", "yml", "toml", "ini", "cfg",
             "conf", "properties", "xml", "sql", "sh", "ps1", "bat", "cmd", "txt", "csv", "html", "css", "gradle",
             "lock", "env", "dockerfile", "tf", "proto", "graphql", "svg", "png", "jpg"}
MAX_SOURCE_BYTES = 1_000_000
MAX_SOURCE_FILES = 20_000
REFS_PER_IDENTIFIER = 3   # an identifier found in more files than this is too generic to tie a doc to code

# Names that mean "README" in other languages; the value is the language.
README_NAMES = {"readme": "en", "leeme": "es", "lisezmoi": "fr", "liesmich": "de", "leiame": "pt", "leggimi": "it"}
LANGS = {"en", "es", "fr", "de", "pt", "it"}
STOPWORDS = {
    "en": "the and of to is in that it for with as are this be by not on or from which you can when".split(),
    "es": "el la de que y en los las del se por con para una un es al lo como más pero sus si cuando".split(),
    "fr": "le la les des et est une dans pour que qui sur pas avec ce sont du au".split(),
    "de": "der die das und ist nicht mit für auf den dem ein eine zu von sich auch".split(),
    "pt": "o a os as de que e em do da para com não uma um é por mais seu quando".split(),
    "it": "il lo la gli le di che e è per con non una un del della sono si".split(),
}

FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
ATX = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
INLINE_CODE = re.compile(r"(`+)(.+?)\1")
LINK = re.compile(r"!?\[(?:[^\]\[]|\[[^\]]*\])*\]\(\s*<?([^)\s>]+)>?(?:\s+[\"'(][^)]*[\"')])?\s*\)")
REF_DEF = re.compile(r"^\s{0,3}\[[^\]]+\]:\s*<?(\S+?)>?(?:\s+.*)?$")
TOKEN = re.compile(r"--[A-Za-z][\w-]*|[A-Za-z_][A-Za-z0-9_]*")
DATED = re.compile(r"(^|[/_-])\d{4}-\d{2}-\d{2}")


# --------------------------------------------------------------------------- git

def git(root: Path, *args: str) -> str | None:
    try:
        p = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", stdin=subprocess.DEVNULL)
    except OSError:
        return None
    return p.stdout if p.returncode == 0 else None


def is_git(root: Path) -> bool:
    out = git(root, "rev-parse", "--show-toplevel")
    return bool(out) and Path(out.strip()).resolve() == root.resolve()


def head(root: Path) -> str | None:
    out = git(root, "rev-parse", "--verify", "-q", "HEAD")
    return out.strip() if out else None


def history(root: Path, limit: int = 5000) -> list[dict]:
    """Commits newest first, each with the files it touched."""
    out = git(root, "log", f"-n{limit}", "--no-merges", "--name-only", "--format=%x1e%H%x1f%cI%x1f%s")
    commits = []
    for chunk in (out or "").split("\x1e")[1:]:
        lines = chunk.strip("\n").split("\n")
        sha, date, subject = (lines[0].split("\x1f") + ["", ""])[:3]
        commits.append({"sha": sha, "date": date, "subject": subject,
                        "files": [f.strip() for f in lines[1:] if f.strip()]})
    return commits


def dirty_files(root: Path) -> set[str]:
    out = git(root, "status", "--porcelain", "--untracked-files=all")
    files = set()
    for line in (out or "").splitlines():
        path = line[3:]
        if " -> " in path:
            path = path.split(" -> ", 1)[1]
        path = path.strip().strip('"')
        if not path.startswith(CACHE_DIR + "/"):
            files.add(path)
    return files


# --------------------------------------------------------------------------- files

def project_files(root: Path) -> list[str]:
    files = None
    if is_git(root):
        out = git(root, "ls-files", "--cached", "--others", "--exclude-standard")
        if out is not None:
            files = [f for f in out.splitlines() if f and (root / f).is_file()]
    if files is None:
        files = []
        for d, dirs, names in os.walk(root):
            dirs[:] = [x for x in dirs if x not in SKIP_DIRS and not x.startswith(".")]
            for n in names:
                files.append((Path(d) / n).relative_to(root).as_posix())
    return sorted(f for f in files if not any(part in SKIP_DIRS for part in f.split("/")[:-1]))


FIXTURE_DIRS = {"fixtures", "fixture", "testdata", "test-data", "test_data", "__snapshots__", "snapshots"}
TEST_DIRS = {"test", "tests", "__tests__", "spec", "specs", "androidtest", "testfixtures", "integrationtest"}


def is_fixture(rel: str) -> bool:
    return any(part.lower() in FIXTURE_DIRS for part in rel.split("/")[:-1])


def is_test(rel: str) -> bool:
    """Test code (or test data) by the usual conventions of Python, JVM, JS/TS, Go, C#, Ruby, Rust."""
    parts = [x.lower() for x in rel.split("/")]
    name = parts[-1]
    if is_fixture(rel) or any(x in TEST_DIRS for x in parts[:-1]):
        return True
    return bool(re.match(r"^test_.*\.py$|^.*_test\.(py|go|rb|rs|exs?)$|^conftest\.py$", name)
                or re.search(r"(Test|Tests|Spec|IT)\.(kt|kts|java|cs|scala|groovy)$", rel.split("/")[-1])
                or re.search(r"\.(test|spec)\.(ts|tsx|js|jsx|mjs|cjs)$", name))


def doc_kind(rel: str) -> str | None:
    """The kind of a documentation file, or None when the file is not documentation."""
    p = Path(rel)
    name, stem = p.name.lower(), p.name.lower().split(".")[0]
    ext = p.suffix.lower()
    if stem in NOT_DOCS or name.startswith(("license", "licence")):
        return None
    parts = [x.lower() for x in p.parts[:-1]]
    if ext not in DOC_EXTS and not (ext in ("", ".txt") and (stem in TEXT_DOC_NAMES or "docs" in parts)):
        return None
    if ext == ".txt" and stem.startswith("requirements"):
        return None
    if any(x in ("progress", "journal", "prompts", "prompt-log", "logs", "minutes", "results", "eval-results") for x in parts) \
            or DATED.search(p.stem):
        return "journal"
    if stem in ("changelog", "changes", "history", "news", "release-notes", "releases"):
        return "changelog"
    if any(x in ("adr", "adrs", "decisions", "decision-records") for x in parts) or re.match(r"^(adr-?)?\d{3,4}-", name):
        return "adr"
    if stem in ("glossary", "glosario", "ubiquitous-language", "vocabulary"):
        return "glossary"
    if stem in ("claude", "agents", "gemini", "copilot-instructions"):
        return "agent-instructions"
    if stem in README_NAMES or re.match(r"^readme[._-]", name):
        return "readme" if len(p.parts) == 1 else "module-readme"
    if stem in ("contributing", "development", "hacking"):
        return "contributing"
    if stem in ("security", "code_of_conduct", "code-of-conduct", "support", "governance"):
        return "policy"
    if re.search(r"runbook|operations|operating|ops|deploy|playbook|troubleshoot|incident|on-?call", stem):
        return "runbook"
    if re.search(r"(^|[-_])(api|cli|config|configuration|settings|reference|usage|commands|options|env)([-_]|$)", stem):
        return "reference"
    if re.search(r"architecture|design|overview|arquitectura", stem):
        return "architecture"
    return "guide"


def counterpart_key(rel: str) -> tuple[str, str | None]:
    """(key shared by translations of the same document, language given by the name or None)."""
    p = Path(rel)
    parent = p.parent.as_posix()
    stem = p.name.split(".")[0].lower()
    if stem in README_NAMES:
        return f"{parent}/README", README_NAMES[stem]
    m = re.match(r"^(.+?)[._-](en|es|fr|de|pt|it)$", p.stem, re.I)
    if m:
        return f"{parent}/{m.group(1).lower()}", m.group(2).lower()
    parts = list(p.parts)
    for i, part in enumerate(parts[:-1]):
        if part.lower() in LANGS:
            rest = parts[:i] + parts[i + 1:]
            return "/".join(rest[:-1] + [Path(rest[-1]).stem.lower()]), part.lower()
    return f"{parent}/{p.stem.lower()}", None


def detect_language(text: str) -> str:
    words = re.findall(r"[a-záéíóúñàèìòùâêîôûäëïöüç]+", text.lower())
    if len(words) < 20:
        return "?"
    scores = {lang: sum(1 for w in words if w in set(sw)) for lang, sw in STOPWORDS.items()}
    best = max(scores, key=scores.get)
    return best if scores[best] >= max(3, len(words) // 50) else "?"


def slug(heading: str) -> str:
    """GitHub-style anchor of a heading."""
    text = re.sub(r"`|\*\*|__|\[([^\]]*)\]\([^)]*\)", r"\1", heading).strip().lower()
    out = []
    for ch in text:
        cat = unicodedata.category(ch)
        if ch in "-_" or cat[0] in "LN":
            out.append(ch)
        elif ch == " ":
            out.append("-")
    return "".join(out)


# --------------------------------------------------------------------------- reading a document

def parse_doc(text: str) -> dict:
    """Headings, inline code spans, fenced-block text and links of a Markdown (or similar) document."""
    headings, spans, links, block_lines = [], [], [], []
    fence = None
    lines = text.splitlines()
    for no, line in enumerate(lines, 1):
        m = FENCE.match(line)
        if fence:
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence):
                fence = None
            else:
                block_lines.append(line)
            continue
        if m:
            fence = m.group(1)
            continue
        h = ATX.match(line)
        if h:
            headings.append({"level": len(h.group(1)), "text": h.group(2).strip(), "line": no})
        elif no > 1 and re.match(r"^(=+|-+)\s*$", line) and lines[no - 2].strip() and not lines[no - 2].startswith(("#", "|", "-", "*")):
            headings.append({"level": 1 if line.strip()[0] == "=" else 2, "text": lines[no - 2].strip(), "line": no - 1})
        for c in INLINE_CODE.finditer(line):
            spans.append({"text": c.group(2).strip(), "line": no})
        without_code = INLINE_CODE.sub("", line)
        for l in LINK.finditer(without_code):
            links.append({"target": l.group(1), "line": no})
        r = REF_DEF.match(without_code)
        if r:
            links.append({"target": r.group(1), "line": no})
    return {"headings": headings, "spans": spans, "links": links, "blocks": "\n".join(block_lines)}


def is_url(target: str) -> bool:
    return "://" in target or target.startswith(("mailto:", "tel:", "//", "data:"))


def looks_like_path(s: str) -> bool:
    if not s or " " in s or is_url(s) or s.startswith(("-", "$", "@", "~", "/")) or re.search(r"[<>{}*|?!=,;()\[\]]", s):
        return False
    if re.match(r"^[A-Za-z]:[\\/]", s):
        return False
    last = s.rstrip("/").split("/")[-1]
    ext = last.rsplit(".", 1)[-1].lower() if "." in last else ""
    if "/" in s:
        return bool(re.match(r"^[\w.\-/]+$", s)) and not re.match(r"^\d", s)
    return ext in PATH_EXTS and bool(re.match(r"^[\w.\-]+$", s)) and last.count(".") >= 1


def distinctive(token: str) -> bool:
    """Identifier-shaped enough that its absence from the code means something."""
    if token.startswith("--"):
        return len(token) > 3
    if len(token) < 4:
        return False
    return bool(re.search(r"[a-z][A-Z]", token) or re.search(r"[A-Za-z0-9]_[A-Za-z0-9]", token))


def span_identifiers(span: str) -> list[str]:
    """Identifiers worth checking in one inline code span: the span itself when it is one identifier (maybe
    dotted, called or decorated), and every flag in a command line."""
    s = span.strip()
    out = [t.split("=")[0] for t in s.split() if re.match(r"^--[A-Za-z][\w-]*$", t.split("=")[0])]
    core = re.sub(r"\(.*\)$", "", s).lstrip("@$").rstrip(":")
    if re.match(r"^[A-Za-z_][\w]*(\.[A-Za-z_][\w]*)*$", core):
        out.append(core.split(".")[-1])
    return [t for t in dict.fromkeys(out) if distinctive(t)]


# --------------------------------------------------------------------------- the source index

def source_index(root: Path, files: list[str], docs: set[str]) -> tuple[dict[str, set[str]], list[str]]:
    """token -> files of the project (not documentation) that contain it."""
    index: dict[str, set[str]] = {}
    notes = []
    sources = [f for f in files if f not in docs and Path(f).suffix.lower() not in BINARY_EXTS]
    if len(sources) > MAX_SOURCE_FILES:
        notes.append(f"only the first {MAX_SOURCE_FILES} of {len(sources)} source files were indexed")
        sources = sources[:MAX_SOURCE_FILES]
    for rel in sources:
        path = root / rel
        try:
            if path.stat().st_size > MAX_SOURCE_BYTES:
                continue
            data = path.read_bytes()
        except OSError:
            continue
        if b"\0" in data[:4096]:
            continue
        text = data.decode("utf-8", errors="replace")
        for tok in set(TOKEN.findall(text)):
            index.setdefault(tok, set()).add(rel)
    return index, notes


# --------------------------------------------------------------------------- building the map

def resolve(root: Path, doc_rel: str, target: str) -> tuple[str | None, str]:
    """(project-relative path of a link or path mention if it exists, anchor). Tries the document's folder,
    then the project root."""
    target, _, anchor = unquote(target).partition("#")
    target = target.split("?")[0]
    if not target:
        return doc_rel, anchor
    for base in ((root / doc_rel).parent, root):
        cand = (base / target).resolve()
        try:
            rel = cand.relative_to(root.resolve()).as_posix()
        except ValueError:
            continue
        if cand.exists():
            return rel, anchor
    return None, anchor


def describe(root: Path, rel: str, doc: dict, index: dict[str, set[str]], files: list[str], docs: set[str],
             check_links: bool = True) -> dict:
    """What a parsed document mentions and which files of the project it refers to. `rel` is the document's
    path in the repository (relative links resolve against it), or None for a page that lives elsewhere."""
    paths, idents, refs, links = [], [], set(), []
    for sp in doc["spans"]:
        s = sp["text"]
        if looks_like_path(s):
            found, _ = resolve(root, rel or "", s)
            paths.append({"path": s, "line": sp["line"], "exists": found is not None, "resolved": found})
            if found:
                refs.add(found)
            continue
        for ident in span_identifiers(s):
            where = sorted(index.get(ident, ()))
            idents.append({"name": ident, "line": sp["line"], "exists": bool(where)})
            if 0 < len(where) <= REFS_PER_IDENTIFIER:
                refs.update(where)
    block_idents = sorted({t for t in TOKEN.findall(doc["blocks"]) if distinctive(t) and t in index})
    for t in block_idents:
        if len(index[t]) <= REFS_PER_IDENTIFIER:
            refs.update(index[t])
    for ln in doc["links"] if check_links else []:
        t = ln["target"]
        if is_url(t):
            continue
        found, anchor = resolve(root, rel or "", t)
        links.append({"target": t, "line": ln["line"], "resolved": found, "anchor": anchor, "ok": found is not None})
        if found and found not in docs:
            refs.add(found)
    expanded = set()
    for r in refs:
        if (root / r).is_dir():
            expanded.update(f for f in files if f.startswith(r.rstrip("/") + "/") and f not in docs)
        elif r not in docs:
            expanded.add(r)
    expanded = {r for r in expanded if not is_test(r)}  # tests changing never make a document stale
    return {"mentions": {"paths": paths, "identifiers": idents, "in_code_blocks": block_idents[:50]},
            "links": links, "code_refs": sorted(expanded)}


def build(root: str | os.PathLike, external_files: list[str | os.PathLike] = ()) -> dict:
    """The documentation map of a project: its repository documents and, when the project lists other
    sources in .docs-keeper.json, the external pages read from snapshots or from entry files."""
    root = Path(root).resolve()
    config = load_config(root)
    use_git = is_git(root)
    files = project_files(root)
    snapshot_dirs = [s["_snapshot_rel"] for s in config["sources"] if s.get("_snapshot_rel")]
    in_snapshot = lambda f: any(f == d or f.startswith(d + "/") for d in snapshot_dirs)  # noqa: E731
    files = [f for f in files if not in_snapshot(f)]
    with_repo = any(s["type"] == "repo" for s in config["sources"])
    docs = {f: k for f in files if with_repo and not is_fixture(f) and (k := doc_kind(f))}
    index, notes = source_index(root, files, {f for f in files if doc_kind(f)})
    commits = history(root) if use_git else []
    dirty = dirty_files(root) if use_git else set()
    if not use_git:
        notes.append("not a git repository: no commits, no staleness")
    last_change: dict[str, int] = {}
    for i, c in enumerate(commits):
        for f in c["files"]:
            last_change.setdefault(f, i)

    def age(path: str) -> int | None:
        """Position of the last change, smaller = newer; -1 for uncommitted changes."""
        return -1 if path in dirty else last_change.get(path)

    parsed, entries, problems = {}, {}, []
    for rel, kind in docs.items():
        try:
            text = (root / rel).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        doc = parse_doc(text)
        parsed[rel] = (doc, text)
        key, named_lang = counterpart_key(rel)
        lang = named_lang or detect_language(text)
        commit = None
        if rel in last_change:
            c = commits[last_change[rel]]
            commit = {"sha": c["sha"][:10], "date": c["date"][:10], "subject": c["subject"]}
        entries[rel] = {
            "path": rel, "location": "repo", "kind": kind, "lang": lang,
            "title": doc["headings"][0]["text"] if doc["headings"] else Path(rel).stem,
            "headings": [h["text"] for h in doc["headings"] if h["level"] <= 3][:40],
            **describe(root, rel, doc, index, files, set(docs)), "last_commit": commit,
            "uncommitted": rel in dirty, "counterparts": [], "_key": key,
        }

    external, source_report = external_entries(root, config, external_files)
    for raw in external:
        doc = parse_doc(raw["text"])
        path = raw["path"]
        while path in entries:
            path += "'"
        headings = raw.get("headings") or [h["text"] for h in doc["headings"] if h["level"] <= 3][:40]
        title = raw.get("title") or (headings[0] if headings else path)
        entries[path] = {
            "path": path, "location": raw["type"], "kind": raw.get("kind") or external_kind(title),
            "lang": raw.get("lang") or detect_language(raw["text"]), "title": title, "headings": headings,
            **describe(root, None, doc, index, files, set(docs), check_links=False),
            "external": {k: raw.get(k) for k in ("source", "id", "url", "last_edited", "last_edited_from", "snapshot_file")},
            "text": raw["text"][:MAX_EXTERNAL_TEXT], "last_commit": None, "uncommitted": False, "counterparts": [],
            "_key": None,
        }
        parsed[path] = (doc, raw["text"])

    groups: dict[str, list[str]] = {}
    for rel, e in entries.items():
        if e["_key"] is not None:
            groups.setdefault(e["_key"], []).append(rel)
    for members in groups.values():
        if len(members) > 1:
            for rel in members:
                entries[rel]["counterparts"] = sorted(m for m in members if m != rel)
    for e in entries.values():
        del e["_key"]

    historical = {"journal", "changelog", "adr"}
    for rel, e in sorted(entries.items()):
        doc, _ = parsed[rel]
        for ln in e["links"]:
            if not ln["ok"]:
                problems.append({"type": "broken-link", "doc": rel, "line": ln["line"], "detail": ln["target"]})
            elif ln["anchor"] and ln["resolved"] in parsed:
                anchors = {slug(h["text"]) for h in parsed[ln["resolved"]][0]["headings"]}
                if ln["anchor"].lower() not in anchors:
                    problems.append({"type": "broken-anchor", "doc": rel, "line": ln["line"], "detail": ln["target"]})
        if e["kind"] in historical:
            continue
        for p in e["mentions"]["paths"]:
            first = p["path"].strip("./").split("/")[0]
            claims_inside = (root / first).exists() or (e["location"] == "repo" and ((root / rel).parent / first).exists())
            if not p["exists"] and "/" in p["path"] and claims_inside:
                problems.append({"type": "missing-path", "doc": rel, "line": p["line"], "detail": p["path"]})
        for i in e["mentions"]["identifiers"]:
            if not i["exists"]:
                problems.append({"type": "missing-identifier", "doc": rel, "line": i["line"], "detail": i["name"]})
        if e["location"] != "repo":
            edited = parse_time((e["external"] or {}).get("last_edited"))
            if use_git and edited:
                changed = []
                for ref in e["code_refs"]:
                    newer = [c for c in commits if ref in c["files"] and (parse_time(c["date"]) or edited) > edited]
                    if newer or ref in dirty:
                        changed.append({"file": ref, "commits": len(newer), "uncommitted": ref in dirty,
                                        "last": (newer[0]["sha"][:10] + " " + newer[0]["subject"]) if newer else "uncommitted"})
                if changed:
                    problems.append({"type": "stale", "doc": rel, "line": None,
                                     "detail": f"{len(changed)} referenced file(s) changed after the page was last edited "
                                               f"({e['external']['last_edited']}, from {e['external'].get('last_edited_from') or 'the source'})",
                                     "changed": changed})
            continue
        doc_age = age(rel)
        if use_git and doc_age is not None and doc_age != -1:
            changed = []
            for ref in e["code_refs"]:
                ref_age = age(ref)
                if ref_age is None or ref_age >= doc_age:
                    continue
                newer = [c for c in commits[:doc_age] if ref in c["files"]]
                changed.append({"file": ref, "commits": len(newer), "uncommitted": ref_age == -1,
                                "last": (newer[0]["sha"][:10] + " " + newer[0]["subject"]) if newer else "uncommitted"})
            if changed:
                problems.append({"type": "stale", "doc": rel, "line": None,
                                 "detail": f"{len(changed)} referenced file(s) changed after {e['last_commit']['sha']}",
                                 "changed": changed})

    seen = set()
    for rel, e in sorted(entries.items()):
        for other in e["counterparts"]:
            pair = tuple(sorted((rel, other)))
            if pair in seen:
                continue
            seen.add(pair)
            a, b = age(pair[0]), age(pair[1])
            if a is None or b is None or a == b:
                continue
            newer, older = (pair[0], pair[1]) if a < b else (pair[1], pair[0])
            older_last = max(a, b)
            touches = ([-1] if newer in dirty else []) + [i for i, c in enumerate(commits) if newer in c["files"]]
            # In step when the older one was edited after the newer one's previous change: the usual
            # "change one, translate it in the next commit" rhythm leaves the translation newest.
            if len(touches) > 1 and older_last < touches[1]:
                continue
            since = [t for t in touches if t < older_last]
            uncommitted = -1 in since
            n = len([t for t in since if t != -1])
            problems.append({"type": "pair-drift", "doc": older, "line": None,
                             "detail": f"{newer} changed after it ({n} commit(s)"
                                       f"{', plus uncommitted edits' if uncommitted else ''})"})

    repo_count = sum(1 for e in entries.values() if e["location"] == "repo")
    for s in source_report:
        if s["type"] == "repo":
            s["status"], s["pages"] = "read", repo_count
    return {
        "schema": SCHEMA, "root": root.name, "git": use_git, "head": head(root) if use_git else None,
        "signature": signature(root, external_files) if use_git else None,
        "languages": sorted({e["lang"] for e in entries.values() if e["lang"] != "?"}),
        "sources": source_report,
        "docs": [entries[k] for k in sorted(entries)], "problems": problems, "notes": notes,
    }


# --------------------------------------------------------------------------- sources outside the repository

CONFIG_FILE = ".docs-keeper.json"
EXTERNAL_FILE = "external.json"
MAX_EXTERNAL_TEXT = 200_000
SOURCE_TYPES = ("repo", "notion", "confluence", "google-docs", "wiki", "url")
SECRET_KEY = re.compile(r"token|secret|password|passwd|api[_-]?key|credential|cookie|bearer|authorization", re.I)
SECRET_VALUE = re.compile(r"^(secret_|ntn_|ATATT|xox[abprs]-|ghp_|gho_|github_pat_|sk-|AKIA|ya29\.|eyJ)")


class ConfigError(ValueError):
    pass


def _check_no_secrets(value, where: str) -> None:
    if isinstance(value, dict):
        for k, v in value.items():
            if SECRET_KEY.search(str(k)):
                raise ConfigError(f"{CONFIG_FILE}: '{where}{k}' looks like a credential. This file holds identifiers "
                                  "only (page ids, space keys, URLs); keep tokens in the connector that reads the source.")
            _check_no_secrets(v, f"{where}{k}.")
    elif isinstance(value, list):
        for i, v in enumerate(value):
            _check_no_secrets(v, f"{where}{i}.")
    elif isinstance(value, str) and SECRET_VALUE.match(value.strip()):
        raise ConfigError(f"{CONFIG_FILE}: the value of '{where.rstrip('.')}' looks like a token; remove it.")


def load_config(root: Path) -> dict:
    """The project's documentation sources. Without .docs-keeper.json: the repository only."""
    path = Path(root) / CONFIG_FILE
    if not path.is_file():
        return {"sources": [{"type": "repo", "name": "repo"}]}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise ConfigError(f"{CONFIG_FILE}: not valid JSON ({e})") from e
    _check_no_secrets(raw, "")
    sources = raw.get("sources") or [{"type": "repo"}]
    out, names = [], set()
    for i, s in enumerate(sources):
        if not isinstance(s, dict) or s.get("type") not in SOURCE_TYPES:
            raise ConfigError(f"{CONFIG_FILE}: source #{i + 1} needs a 'type', one of {', '.join(SOURCE_TYPES)}")
        s = dict(s)
        s.setdefault("name", s["type"] if s["type"] not in names else f"{s['type']}-{i + 1}")
        if s["name"] in names:
            raise ConfigError(f"{CONFIG_FILE}: two sources are named {s['name']!r}")
        names.add(s["name"])
        if s.get("snapshot"):
            snap = (Path(root) / s["snapshot"]).resolve()
            s["_snapshot_path"] = str(snap)
            try:
                s["_snapshot_rel"] = snap.relative_to(Path(root).resolve()).as_posix()
            except ValueError:
                s["_snapshot_rel"] = None
        out.append(s)
    return {**raw, "sources": out}


def external_kind(title: str) -> str:
    slugged = re.sub(r"[^\w]+", "-", title.lower()).strip("-") or "page"
    kind = doc_kind(f"docs/{slugged}.md")
    return kind if kind not in (None, "readme", "module-readme") else "guide"


def parse_time(value) -> "dt.datetime | None":
    """An ISO date or date-time as an aware datetime (UTC when no zone is given), or None."""
    if not value:
        return None
    text = str(value).strip().replace("Z", "+00:00")
    try:
        t = dt.datetime.fromisoformat(text)
    except ValueError:
        m = re.search(r"\d{4}-\d{2}-\d{2}", text)
        if not m:
            return None
        t = dt.datetime.fromisoformat(m.group(0))
    return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)


class _HtmlText(HTMLParser):
    """HTML (a Confluence or Notion export) to the Markdown subset parse_doc understands."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.title, self.skip, self.pre, self.href = [], "", 0, False, None
        self.in_title = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("script", "style"):
            self.skip += 1
        elif tag == "title":
            self.in_title = True
        elif re.fullmatch(r"h[1-6]", tag):
            self.out.append("\n\n" + "#" * int(tag[1]) + " ")
        elif tag == "pre":
            self.pre = True
            self.out.append("\n```\n")
        elif tag in ("code", "tt", "kbd") and not self.pre:
            self.out.append("`")
        elif tag == "a" and a.get("href"):
            self.href = a["href"]
            self.out.append("[")
        elif tag in ("p", "div", "br", "li", "tr", "table", "ul", "ol"):
            self.out.append("\n- " if tag == "li" else "\n")
        elif tag in ("td", "th"):
            self.out.append(" | ")

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.skip = max(0, self.skip - 1)
        elif tag == "title":
            self.in_title = False
        elif re.fullmatch(r"h[1-6]", tag):
            self.out.append("\n")
        elif tag == "pre":
            self.pre = False
            self.out.append("\n```\n")
        elif tag in ("code", "tt", "kbd") and not self.pre:
            self.out.append("`")
        elif tag == "a" and self.href is not None:
            self.out.append(f"]({self.href})")
            self.href = None

    def handle_data(self, data):
        if self.skip:
            return
        if self.in_title:
            self.title += data
            return
        self.out.append(data if self.pre else re.sub(r"\s+", " ", data))

    def text(self) -> str:
        lines = [l.rstrip() for l in "".join(self.out).splitlines()]
        text = "\n".join(l if l.strip() else "" for l in lines)
        return re.sub(r"\n{3,}", "\n\n", text).strip() + "\n"


def html_to_markdown(html: str) -> tuple[str, str]:
    """(Markdown-ish text, <title>) of an HTML page."""
    p = _HtmlText()
    p.feed(html)
    return p.text(), p.title.strip()


LAST_EDITED_LINE = re.compile(r"(last (edited|updated|modified)[^:\n]*|updated|modificad[oa]|editad[oa])\s*:\s*(.+)", re.I)


def read_snapshot(source: dict) -> tuple[list[dict], str | None]:
    """Pages of an exported folder (Markdown or HTML, as Notion and Confluence export them)."""
    folder = Path(source["_snapshot_path"])
    if not folder.is_dir():
        return [], f"snapshot folder not found: {source['snapshot']}"
    pages = []
    for f in sorted(folder.rglob("*")):
        if not f.is_file() or f.suffix.lower() not in (".md", ".markdown", ".html", ".htm"):
            continue
        raw = f.read_text(encoding="utf-8", errors="replace")
        title = ""
        if f.suffix.lower() in (".html", ".htm"):
            raw, title = html_to_markdown(raw)
        rel = f.relative_to(folder).as_posix()
        edited, edited_from = None, None
        m = LAST_EDITED_LINE.search(raw)
        if m and parse_time(m.group(3)):
            edited, edited_from = parse_time(m.group(3)).isoformat(), "the page's own 'last edited' line"
        else:
            edited = dt.datetime.fromtimestamp(f.stat().st_mtime, dt.timezone.utc).isoformat(timespec="seconds")
            edited_from = "the export file's time (an upper bound of the real edit)"
        first = re.search(r"^#{1,6}\s+(.+)$", raw, re.M)
        title = (first.group(1).strip() if first else "") or re.sub(r"\s+[0-9a-f]{32}$", "", title or f.stem)
        pages.append({"source": source["name"], "type": source["type"], "path": f"{source['name']}:{rel}",
                      "title": title, "text": raw, "last_edited": edited, "last_edited_from": edited_from,
                      "snapshot_file": (Path(source["snapshot"]) / rel).as_posix(), "id": None, "url": None})
    return pages, None


def external_entries(root: Path, config: dict, external_files=()) -> tuple[list[dict], list[dict]]:
    """External pages from every source's snapshot and from entry files (.docs-keeper/external.json and any
    passed), plus a report of what was and was not seen for each source."""
    by_name = {s["name"]: s for s in config["sources"]}
    report = [{"name": s["name"], "type": s["type"], "where": _where(s), "status": "not seen", "pages": 0}
              for s in config["sources"]]
    pages = []
    for s in config["sources"]:
        if s["type"] != "repo" and s.get("_snapshot_path"):
            got, err = read_snapshot(s)
            pages += got
            r = next(x for x in report if x["name"] == s["name"])
            r["status"], r["pages"] = (f"snapshot {s['snapshot']}", len(got)) if not err else (err, 0)
    files = [Path(root) / CACHE_DIR / EXTERNAL_FILE] + [Path(f) for f in external_files]
    for f in files:
        if not f.is_file():
            continue
        data = json.loads(f.read_text(encoding="utf-8"))
        for i, e in enumerate(data.get("entries", data) if isinstance(data, dict) else data):
            src = by_name.get(e.get("source")) or next((s for s in config["sources"] if s["type"] == e.get("source")), None)
            if src is None:
                raise ConfigError(f"{f.name} entry #{i + 1}: source {e.get('source')!r} is not listed in {CONFIG_FILE}")
            text = e.get("text") or "\n".join(f"## {h}" for h in e.get("headings", []))
            if e.get("title") and not text.lstrip().startswith("#"):
                text = f"# {e['title']}\n\n{text}"
            ident = e.get("url") or e.get("id") or e.get("title") or f"entry-{i + 1}"
            pages.append({"source": src["name"], "type": src["type"], "path": f"{src['name']}:{e.get('title') or ident}",
                          "title": e.get("title"), "text": text, "id": e.get("id"), "url": e.get("url"),
                          "last_edited": e.get("last_edited"), "last_edited_from": e.get("last_edited_from") or "the connector",
                          "kind": e.get("kind"), "headings": e.get("headings"), "snapshot_file": None})
            r = next(x for x in report if x["name"] == src["name"])
            r["pages"] += 1
            if not r["status"].startswith("snapshot"):
                r["status"] = f"entries from {f.name}"
    return pages, report


def _where(s: dict) -> str:
    keys = ("roots", "databases", "space", "root_page", "url", "folder", "snapshot")
    return ", ".join(f"{k}={s[k]}" for k in keys if s.get(k)) or ("this repository" if s["type"] == "repo" else "")


# --------------------------------------------------------------------------- cache

def signature(root: Path, external_files=()) -> str:
    """Changes whenever HEAD, the working tree, the sources configuration, an entry file or a snapshot
    outside the repository changes."""
    h = hashlib.sha1()
    h.update((head(root) or "").encode())
    for f in sorted(dirty_files(root)):  # the cache folder is left out: writing it must not invalidate it
        try:
            h.update(f"{f}:{(root / f).stat().st_mtime_ns}".encode())
        except OSError:
            pass
    watched = [root / CONFIG_FILE, root / CACHE_DIR / EXTERNAL_FILE, *map(Path, external_files)]
    try:
        for s in load_config(root)["sources"]:
            if s.get("_snapshot_path"):
                watched += sorted(p for p in Path(s["_snapshot_path"]).rglob("*") if p.is_file())
    except ConfigError:
        pass
    for p in watched:
        try:
            h.update(f"{p}:{p.stat().st_mtime_ns}".encode())
        except OSError:
            h.update(f"{p}:-".encode())
    return h.hexdigest()


def cache_path(root: Path) -> Path:
    return Path(root) / CACHE_DIR / CACHE_FILE


def load_or_build(root: str | os.PathLike, refresh: bool = False, write: bool = True,
                  external_files=()) -> tuple[dict, bool]:
    """(map, reused): the cached map when nothing it was built from has changed since it was written."""
    root = Path(root).resolve()
    cp = cache_path(root)
    if not refresh and cp.is_file() and is_git(root):
        try:
            cached = json.loads(cp.read_text(encoding="utf-8"))
            if cached.get("schema") == SCHEMA and cached.get("signature") == signature(root, external_files):
                return cached, True
        except (OSError, json.JSONDecodeError):
            pass
    m = build(root, external_files)
    if write:
        cp.parent.mkdir(parents=True, exist_ok=True)
        cp.write_text(json.dumps(m, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return m, False


# --------------------------------------------------------------------------- summary

PROBLEM_TITLES = {"broken-link": "Broken links", "broken-anchor": "Broken anchors",
                  "missing-path": "Paths that no longer exist", "missing-identifier": "Identifiers not found in the code",
                  "stale": "Probably stale (referenced code changed after the document)",
                  "pair-drift": "Language counterparts out of step"}


def markdown(m: dict, max_items: int = 15) -> str:
    docs = m["docs"]
    kinds: dict[str, int] = {}
    for d in docs:
        kinds[d["kind"]] = kinds.get(d["kind"], 0) + 1
    out = [f"# Documentation map — {m['root']}", ""]
    head_txt = f" at {m['head'][:10]}" if m.get("head") else ""
    out.append(f"{len(docs)} documents{head_txt} · languages: {', '.join(m['languages']) or 'unknown'} · "
               + ", ".join(f"{k} {n}" for k, n in sorted(kinds.items())))
    sources = m.get("sources") or []
    if len(sources) > 1 or any(s["type"] != "repo" for s in sources):
        out.append("Sources: " + " · ".join(
            f"{s['name']} ({s['type']}{', ' + s['where'] if s['where'] and s['type'] != 'repo' else ''}): "
            + (f"{s['pages']} page(s), {s['status']}" if s["status"] != "not seen" else "**NOT SEEN**")
            for s in sources))
        unseen = [s for s in sources if s["status"] == "not seen" or (s["pages"] == 0 and s["type"] != "repo")]
        if unseen:
            out.append("> Not in this map: " + ", ".join(f"{s['name']} ({s['type']})" for s in unseen)
                       + ". Read them through a connector of the session and pass the pages with `--external`, or "
                         "export them to a snapshot folder; until then the map is incomplete.")
    pairs = sorted({tuple(sorted([d["path"], *d["counterparts"]])) for d in docs if d["counterparts"]})
    if pairs:
        out.append("Language counterparts: " + "; ".join(" ↔ ".join(p) for p in pairs))
    out += ["", "| Document | Where | Kind | Lang | About | Last change |", "|---|---|---|---|---|---|"]
    order = ["readme", "changelog", "reference", "architecture", "adr", "glossary", "runbook", "contributing",
             "module-readme", "guide", "agent-instructions", "policy", "journal"]
    shown = sorted(docs, key=lambda d: (order.index(d["kind"]) if d["kind"] in order else 99, d["path"]))
    for d in shown[:max_items * 2]:
        lc = d["last_commit"]
        if d.get("external"):
            when = f"edited {str(d['external'].get('last_edited') or '?')[:10]}"
        else:
            when = f"{lc['date']} {lc['sha'][:7]}" if lc else ("uncommitted" if d["uncommitted"] else "—")
        about = d["title"] + (f" ({len(d['headings'])} sections)" if len(d["headings"]) > 1 else "")
        where = d.get("location", "repo")
        if d.get("external") and d["external"].get("url"):
            where = f"[{where}]({d['external']['url']})"
        out.append(f"| `{d['path']}` | {where} | {d['kind']} | {d['lang']} | {about[:70]} | {when} |")
    if len(shown) > max_items * 2:
        out.append(f"| … {len(shown) - max_items * 2} more in the JSON | | | | | |")
    out.append("")
    if not m["problems"]:
        out.append("No problems found.")
    for ptype, title in PROBLEM_TITLES.items():
        items = [p for p in m["problems"] if p["type"] == ptype]
        if not items:
            continue
        out += [f"## {title} ({len(items)})", ""]
        for p in items[:max_items]:
            loc = f"{p['doc']}:{p['line']}" if p.get("line") else p["doc"]
            line = f"- `{loc}` — {p['detail']}"
            if p["type"] == "stale":
                line += ": " + ", ".join(f"`{c['file']}` ({c['last']})" for c in p["changed"][:4])
            out.append(line)
        if len(items) > max_items:
            out.append(f"- … {len(items) - max_items} more in the JSON")
        out.append("")
    for n in m.get("notes", []):
        out.append(f"> {n}")
    return "\n".join(out).rstrip() + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root", nargs="?", default=".", help="project root (default: current folder)")
    ap.add_argument("--json", metavar="FILE", help="write the whole map as JSON to FILE ('-' for stdout)")
    ap.add_argument("--external", metavar="FILE", action="append", default=[],
                    help=f"external pages read through a connector (JSON); {CACHE_DIR}/{EXTERNAL_FILE} is always read")
    ap.add_argument("--no-write", action="store_true", help=f"do not write {CACHE_DIR}/{CACHE_FILE}")
    ap.add_argument("--refresh", action="store_true", help="ignore the cache")
    ap.add_argument("--max-items", type=int, default=15, help="items per section in the summary (default 15)")
    args = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    root = Path(args.root)
    if not root.is_dir():
        ap.error(f"not a folder: {root}")
    try:
        m, _ = load_or_build(root, refresh=args.refresh, write=not args.no_write, external_files=args.external)
    except ConfigError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if args.json == "-":
        print(json.dumps(m, indent=1, ensure_ascii=False))
        return 0
    if args.json:
        Path(args.json).write_text(json.dumps(m, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(markdown(m, args.max_items))
    return 0


if __name__ == "__main__":
    sys.exit(main())
