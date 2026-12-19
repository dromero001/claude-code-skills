"""Which files of a project are knowledge, and of which kind.

Each Markdown file belongs to at most one kind, tried in ``KIND_ORDER``. The patterns are globs over the path relative
to the project root, with forward slashes, matched case-insensitively (``**`` crosses folders, ``*`` does not). A
project can replace the patterns of any kind and add exclusions with a ``.project-knowledge.json`` file:

    {"sources": {"decision": ["architecture/adr/**"], "design": ["handbook/**"]},
     "exclude": ["docs/archive/**"]}
"""
import json
import os
import re

KIND_ORDER = ("decision", "glossary", "changelog", "rules", "readme", "design")

DEFAULT_SOURCES = {
    "decision": ["docs/adr/**", "docs/adrs/**", "docs/decisions/**", "docs/architecture/decisions/**",
                 "docs/architecture-decisions/**", "doc/adr/**", "doc/decisions/**", "adr/**", "adrs/**",
                 "decisions/**", "architecture/decisions/**"],
    "glossary": ["**/GLOSSARY.md", "**/ubiquitous-language.md", "**/GLOSARIO.md"],
    "changelog": ["CHANGELOG.md", "CHANGES.md", "HISTORY.md", "docs/CHANGELOG.md"],
    "rules": ["**/CLAUDE.md", ".claude/rules/**", "**/AGENTS.md", "CONTRIBUTING.md", "docs/CONTRIBUTING.md",
              ".github/CONTRIBUTING.md"],
    "readme": ["**/README.md", "**/LEEME.md"],
    "design": ["docs/**", "doc/**", "rfcs/**", "**/DESIGN.md", "**/ARCHITECTURE.md"],
}
DEFAULT_EXCLUDE = ["**/node_modules/**", "**/fixtures/**", "**/testdata/**", "**/*template*"]
EXTENSIONS = (".md", ".markdown", ".mdx")
SKIPPED_DIRS = {"node_modules", "build", "dist", "out", "target", "bin", "obj", "vendor", "coverage", "venv",
                "__pycache__", "site-packages"}
VISIBLE_DOT_DIRS = {".github", ".claude"}
MAX_FILE_BYTES = 1_000_000
CONFIG_FILE = ".project-knowledge.json"


def glob_regex(pattern):
    """Compile a ``**``/``*``/``?`` glob over forward-slash paths into a case-insensitive regex."""
    out, i = [], 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out.append("(?:.*/)?")
            i += 3
        elif pattern.startswith("**", i):
            out.append(".*")
            i += 2
        elif pattern[i] == "*":
            out.append("[^/]*")
            i += 1
        elif pattern[i] == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(pattern[i]))
            i += 1
    return re.compile("".join(out) + r"\Z", re.IGNORECASE)


class Sources:
    """Classifies project files into knowledge kinds."""

    def __init__(self, sources=None, exclude=None):
        merged = dict(DEFAULT_SOURCES)
        for kind, patterns in (sources or {}).items():
            if kind not in DEFAULT_SOURCES:
                raise ValueError(f"unknown kind {kind!r}; expected one of {', '.join(KIND_ORDER)}")
            merged[kind] = list(patterns)
        self.patterns = merged
        self._kinds = [(kind, [glob_regex(p) for p in merged[kind]]) for kind in KIND_ORDER]
        self._exclude = [glob_regex(p) for p in DEFAULT_EXCLUDE + list(exclude or [])]

    @classmethod
    def load(cls, root, config_path=None):
        """Defaults, overridden by ``config_path`` or by ``<root>/.project-knowledge.json`` when present."""
        path = config_path or os.path.join(root, CONFIG_FILE)
        if not os.path.isfile(path):
            if config_path:
                raise FileNotFoundError(config_path)
            return cls()
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return cls(data.get("sources"), data.get("exclude"))

    def kind_of(self, rel_path):
        """The kind of a file (relative path, forward slashes), or None when it is not knowledge."""
        if not rel_path.lower().endswith(EXTENSIONS) or any(rx.match(rel_path) for rx in self._exclude):
            return None
        for kind, regexes in self._kinds:
            if any(rx.match(rel_path) for rx in regexes):
                return kind
        return None

    def scan(self, root):
        """``{relative path: (kind, mtime_ns, size)}`` for every knowledge file under ``root``. Only stats files."""
        found = {}
        for directory, dirs, files in os.walk(root):
            dirs[:] = sorted(d for d in dirs if d not in SKIPPED_DIRS
                             and (not d.startswith(".") or d in VISIBLE_DOT_DIRS))
            rel_dir = os.path.relpath(directory, root).replace(os.sep, "/")
            for name in files:
                rel = name if rel_dir == "." else f"{rel_dir}/{name}"
                kind = self.kind_of(rel)
                if not kind:
                    continue
                try:
                    st = os.stat(os.path.join(directory, name))
                except OSError:
                    continue
                if st.st_size <= MAX_FILE_BYTES:
                    found[rel] = (kind, st.st_mtime_ns, st.st_size)
        return found
