#!/usr/bin/env python3
"""Decide, for one change, which documents (if any) it should update — and say why.

    python doc_impact.py [ROOT]                      # since the last checkpoint, else the last commit; working tree included
    python doc_impact.py [ROOT] --range A..B         # a commit range
    python doc_impact.py [ROOT] --since REF          # REF to the working tree
    python doc_impact.py [ROOT] --diff change.diff   # a unified diff ('-' for stdin), e.g. `git diff main...`
    python doc_impact.py [ROOT] --message "fix: …"   # what the change is for (commit messages are read when there are commits)
    python doc_impact.py [ROOT] --json -             # JSON instead of Markdown
    python doc_impact.py [ROOT] --record-checkpoint  # after the documents are settled: remember HEAD

Each changed file is classified (user-visible feature, behaviour change, bug fix, API / CLI / config change,
new dependency, architectural decision, new domain term, operational change, refactor/internal, test-only,
docs-only) by deterministic heuristics, and the change is mapped through the documentation map to candidate
documents, each with its reasons and a confidence. "No documentation needed" is a legitimate answer and is
given, with its reason, when nothing a reader relies on changed. The output is a starting point for a person
or an agent who reads the diff and the documents and decides; it never edits anything.

Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import doc_map  # noqa: E402

CHECKPOINT_FILE = "checkpoint.json"
EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"

LABELS = ("user-visible feature", "behaviour change", "bug fix", "api change", "cli change", "config change",
          "new dependency", "architectural decision", "new domain term", "operational change",
          "refactor/internal", "test-only", "docs-only")
USER_FACING = {"user-visible feature", "behaviour change", "bug fix", "api change", "cli change", "config change",
               "new dependency", "operational change"}

KEYWORDS = set("""and as assert async await break case catch class const continue def default del do elif else enum
except export extends false final finally for from fun func function global if implements import in interface is
lambda let new nil none not null object or override package pass private protected public raise return self static
super switch this throw throws true try type val var void when while with yield string int bool boolean float
double long char byte list dict map set str len print println string_view none true false""".split())

MANIFESTS = {"requirements.txt", "requirements-dev.txt", "pyproject.toml", "setup.py", "setup.cfg", "pipfile",
             "package.json", "build.gradle", "build.gradle.kts", "pom.xml", "go.mod", "cargo.toml", "gemfile",
             "composer.json", "libs.versions.toml", "environment.yml", "packages.config", "directory.packages.props"}
DEP_LINE = [
    re.compile(r"^\s*([A-Za-z0-9][\w.\-\[\]]*)\s*(?:[=<>!~]=?|@|$)"),                       # requirements
    re.compile(r"^\s*\"([@\w./\-]+)\"\s*:\s*\"[\^~><=*\d]"),                                  # package.json
    re.compile(r"^\s*\"([A-Za-z0-9][\w.\-\[\]]*)\s*[=<>!~]"),                                 # pyproject list
    re.compile(r"(?:implementation|api|compileOnly|runtimeOnly|testImplementation|kapt|ksp)\s*\(?\s*[\"']([^\"':]+:[^\"':]+)"),
    re.compile(r"<artifactId>([^<]+)</artifactId>"),                                          # maven
    re.compile(r"^\s*([a-z0-9.\-]+\.[a-z]+/[\w./\-]+)\s+v\d"),                                # go.mod
    re.compile(r"^\s*gem\s+['\"]([^'\"]+)"),                                                  # Gemfile
    re.compile(r"PackageReference\s+Include=\"([^\"]+)\""),                                   # .NET
    re.compile(r"^\s*([\w\-]+)\s*=\s*(?:\"[\d^~*]|\{\s*version)"),                            # Cargo / poetry
]
TEST_DEP = re.compile(r"testImplementation|androidTestImplementation|devDependencies|\[dev|-dev|pytest|junit|mockk|mockito", re.I)

OPS_PATTERNS = re.compile(r"(^|/)(dockerfile[^/]*|docker-compose[^/]*|compose\.ya?ml|procfile|makefile|jenkinsfile|"
                          r"\.gitlab-ci\.yml|[^/]+\.service|[^/]+\.tf|helm/.*|charts/.*|k8s/.*|kubernetes/.*|deploy[^/]*|"
                          r"\.github/workflows/[^/]+|migrations?/.*|db/migrat.*|alembic/.*|flyway/.*|liquibase/.*|"
                          r"[^/]*/v\d+__[^/]+\.sql|ansible/.*|systemd/.*)$", re.I)
CONFIG_FILE = re.compile(r"(^|/)(\.env[^/]*|[^/]*\.(ya?ml|toml|ini|cfg|conf|properties)|"
                         r"(config|settings|appsettings)[^/]*\.json)$", re.I)
CONFIG_READ = [
    re.compile(r"(?:os\.environ(?:\.get)?\s*[\[(]\s*|os\.getenv\(\s*|System\.getenv\(\s*|getenv\(\s*|ENV\[\s*)[\"']([A-Za-z_][\w.]*)[\"']"),
    re.compile(r"process\.env\.([A-Za-z_]\w*)"),
    re.compile(r"process\.env\[[\"']([A-Za-z_]\w*)"),
    re.compile(r"@Value\(\s*\"\$\{([\w.\-]+)"),
    re.compile(r"\b(?:config|conf|cfg|settings|options)(?:\.get(?:String|Int|Bool|Boolean|Long|Float)?)?\s*[\[(]\s*[\"']([\w.\-]+)[\"']"),
]
CLI_OPTION = [
    re.compile(r"add_argument\(\s*[\"'](-{1,2}[\w\-]+)"),
    re.compile(r"(?:click|typer)\.(?:option|argument)\(\s*[\"'](-{1,2}[\w\-]+)"),
    re.compile(r"\.option\(\s*[\"'](-{1,2}[\w\-]+)"),
    re.compile(r"option\(\s*[\"'](--[\w\-]+)"),
    re.compile(r"@Option\(\s*names\s*=\s*\{?\s*\"(-{1,2}[\w\-]+)"),
    re.compile(r"flag\.\w+\(\s*\"([\w\-]+)\""),
    re.compile(r"[\"'](--[a-z][\w\-]+)[\"']"),
]
CLI_COMMAND = [re.compile(r"add_parser\(\s*[\"']([\w\-]+)"), re.compile(r"\.command\(\s*[\"']([\w\-]+)"),
               re.compile(r"subcommands?\s*\(\s*[\"']([\w\-]+)")]
ROUTE = [
    re.compile(r"@\w+\.(?:get|post|put|delete|patch|route|head|options)\(\s*[\"']([^\"']+)"),
    re.compile(r"@(?:Get|Post|Put|Delete|Patch|Request)Mapping\(\s*(?:value\s*=\s*|path\s*=\s*)?\"([^\"]*)"),
    re.compile(r"\b(?:app|router|server|api|route)\.(?:get|post|put|delete|patch|all|use)\(\s*[\"'`]([^\"'`]+)"),
    re.compile(r"@(?:GET|POST|PUT|DELETE|PATCH|Path)\(\s*\"([^\"]*)"),
    re.compile(r"\b(?:get|post|put|delete|patch)\(\s*\"(/[^\"]*)\"\s*\)\s*\{"),          # Ktor
    re.compile(r"\[(?:Http(?:Get|Post|Put|Delete|Patch)|Route)\(\s*\"([^\"]*)"),          # ASP.NET
]
PUBLIC_DEF = [
    re.compile(r"^(?:async\s+)?def\s+([A-Za-z]\w*)\s*\("),                                   # Python, top level
    re.compile(r"^class\s+([A-Za-z]\w*)"),
    re.compile(r"^\s*export\s+(?:default\s+)?(?:async\s+)?(?:function|class|const|let|interface|type|enum)\s+([A-Za-z_]\w*)"),
    re.compile(r"^\s*public\s+(?:static\s+|final\s+|abstract\s+|sealed\s+|async\s+|override\s+|virtual\s+)*"
               r"(?:class|interface|record|enum|[\w<>\[\],.?]+)\s+([A-Za-z_]\w*)\s*[({<]"),
    re.compile(r"^(?:(?:data|enum|sealed|abstract|open|value|inline)\s+)*(?:class|interface|object|fun)\s+(?:<[^>]+>\s*)?([A-Za-z_]\w*)"),  # Kotlin top level
    re.compile(r"^func\s+(?:\([^)]*\)\s*)?([A-Z]\w*)"),                                     # Go, exported
    re.compile(r"^pub\s+(?:fn|struct|enum|trait)\s+([A-Za-z_]\w*)"),                         # Rust
]
TYPE_DEF = re.compile(r"^\s*(?:export\s+)?(?:public\s+|internal\s+)?(?:(?:data|enum|sealed|abstract|open|value|final|record)\s+)*"
                      r"(?:class|interface|record|enum|struct|type|object)\s+([A-Z][A-Za-z0-9]+)")
TECHNICAL_SUFFIX = re.compile(r"(Repository|Service|Controller|Dto|DTO|Mapper|Adapter|Port|Config|Configuration|Factory|"
                              r"Exception|Error|Test|Tests|Impl|Handler|Client|Utils?|Helper|Module|Provider|Manager|"
                              r"Builder|Request|Response|Entity|Dao|DAO|Gateway|Listener|View|ViewModel|Screen|Activity|"
                              r"Fragment|Component|Router|Resolver|Serializer|Parser|Command|Query|Plugin|Main|App)$")
DOMAIN_DIRS = {"domain", "model", "models", "entities", "entity", "core", "dominio", "modelo", "business"}
IMPORT = [re.compile(r"^\s*import\s+([\w.]+)"), re.compile(r"^\s*from\s+([\w.]+)\s+import"),
          re.compile(r"^\s*(?:import|export)\s+.*?from\s+[\"']([^\"']+)"), re.compile(r"require\(\s*[\"']([^\"']+)"),
          re.compile(r"^\s*using\s+([\w.]+)\s*;"), re.compile(r"^\s*\"([\w./\-]+)\"\s*$")]
INFRA = re.compile(r"^(sqlite3|sqlalchemy|psycopg2?|pymysql|mysql|pymongo|motor|redis|aioredis|kafka|confluent_kafka|"
                   r"pika|boto3|botocore|google\.cloud|azure|celery|elasticsearch|flask|django|fastapi|starlette|"
                   r"grpc|java\.sql|javax\.persistence|jakarta\.persistence|org\.hibernate|org\.springframework|"
                   r"io\.ktor|org\.jetbrains\.exposed|androidx\.room|com\.mongodb|org\.apache\.kafka|"
                   r"typeorm|prisma|@prisma|mongoose|sequelize|knex|pg|mysql2|ioredis|express|koa|@nestjs|kafkajs|"
                   r"amqplib|Microsoft\.EntityFrameworkCore|Npgsql|StackExchange\.Redis|database/sql|gorm)(\b|[./]|$)")
BUG_WORDS = re.compile(r"\b(fix(e[sd])?|bug(fix)?|hotfix|regression|crash(es)?|broken|wrong|incorrect|"
                       r"corrige|corregid[oa]|arregl[aoe]|soluciona|fallo|error)\b", re.I)
LITERAL = re.compile(r"\"(?:[^\"\\]|\\.)*\"|'(?:[^'\\]|\\.)*'|\b\d+(?:\.\d+)?\b")
FEATURE_WORDS = re.compile(r"\b(add(s|ed)?|new|support(s|ed)?|introduc(e|es|ed)|allow(s|ed)?|"
                           r"añade|nuevo|nueva|permite|soporta)\b", re.I)

SECTION_HINTS = {
    "cli change": r"usage|options?|commands?|flags?|cli|arguments|uso|opciones|comandos",
    "config change": r"config|settings|environment|variables|options|configuraci|ajustes|entorno",
    "api change": r"api|endpoints?|routes?|reference|interface|referencia",
    "new dependency": r"install|requirements?|prerequisites|dependenc|setup|getting started|build|requisitos|instalaci|dependencias",
    "operational change": r"deploy|operat|run(ning)?|monitor|docker|migrat|release|ci|despliegue|operaci|ejecuci",
    "bug fix": r"known (issues|problems|bugs)|limitations?|troubleshoot|caveats|faq|problemas conocidos|limitaciones|errores conocidos",
    "user-visible feature": r"features?|usage|what it does|how to|uso|funcionalidades|qué hace",
    "behaviour change": r"usage|behaviou?r|how it works|defaults?|uso|comportamiento|funcionamiento",
}


# --------------------------------------------------------------------------- the change

@dataclass
class FileChange:
    path: str
    old_path: str | None = None
    status: str = "modified"          # added | deleted | modified | renamed
    added: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)
    binary: bool = False
    labels: list[str] = field(default_factory=list)
    evidence: list[str] = field(default_factory=list)


def _unquote_path(p: str) -> str:
    p = p.strip()
    if p.startswith('"') and p.endswith('"'):
        p = p[1:-1].encode("latin-1", "backslashreplace").decode("unicode_escape").encode("latin-1").decode("utf-8", "replace")
    return p


def parse_diff(text: str) -> list[FileChange]:
    """Unified diff (git or plain) -> one FileChange per file. Hunk line counts decide where a hunk ends, so a
    removed line that starts with `--` is never taken for a file header."""
    changes: list[FileChange] = []
    cur: FileChange | None = None
    old_left = new_left = 0
    pending_old: str | None = None
    for line in text.splitlines():
        if old_left > 0 or new_left > 0:
            tag, body = line[:1], line[1:]
            if tag == "+":
                cur.added.append(body)
                new_left -= 1
            elif tag == "-":
                cur.removed.append(body)
                old_left -= 1
            elif tag == "\\":
                pass
            else:  # context (a blank context line may have lost its leading space)
                old_left -= 1
                new_left -= 1
            continue
        if line.startswith("diff --git "):
            m = re.match(r'^diff --git ("?a/.+?"?) ("?b/.+"?)$', line)
            b = _unquote_path(m.group(2))[2:] if m else line.rsplit(" b/", 1)[-1]
            a = _unquote_path(m.group(1))[2:] if m else b
            cur = FileChange(path=b, old_path=a if a != b else None, status="renamed" if a != b else "modified")
            changes.append(cur)
            pending_old = None
        elif line.startswith("--- "):
            src = _unquote_path(line[4:].split("	")[0])
            pending_old = src
            if cur is None or cur.added or cur.removed or getattr(cur, "_headers", False):
                cur = FileChange(path="")
                changes.append(cur)
            cur._headers = True
            if src == "/dev/null":
                cur.status = "added"
            elif not cur.path:
                cur.old_path = src[2:] if src.startswith("a/") else src
        elif line.startswith("+++ ") and cur is not None and pending_old is not None:
            dst = _unquote_path(line[4:].split("	")[0])
            if dst == "/dev/null":
                cur.status = "deleted"
                cur.path = cur.path or cur.old_path or ""
            else:
                cur.path = dst[2:] if dst.startswith("b/") else dst
            if cur.old_path == cur.path:
                cur.old_path = None
            pending_old = None
        elif cur is None:
            continue
        elif line.startswith("new file mode"):
            cur.status = "added"
        elif line.startswith("deleted file mode"):
            cur.status = "deleted"
        elif line.startswith("rename from "):
            cur.old_path, cur.status = line[12:].strip(), "renamed"
        elif line.startswith("rename to "):
            cur.path = line[10:].strip()
        elif line.startswith("Binary files "):
            cur.binary = True
        elif line.startswith("@@"):
            m = re.match(r"^@@ -\d+(?:,(\d+))? \+\d+(?:,(\d+))? @@", line)
            if m:
                old_left = int(m.group(1)) if m.group(1) is not None else 1
                new_left = int(m.group(2)) if m.group(2) is not None else 1
    for c in changes:
        if c.status == "renamed" and c.old_path in (None, c.path):
            c.status, c.old_path = "modified", None
        if c.status == "added":
            c.old_path = None
        if c.status == "deleted" and not c.path:
            c.path = c.old_path or ""
        c.__dict__.pop("_headers", None)
    return [c for c in changes if c.path]


def checkpoint_path(root: Path) -> Path:
    return root / doc_map.CACHE_DIR / CHECKPOINT_FILE


def read_checkpoint(root: Path) -> dict | None:
    try:
        data = json.loads(checkpoint_path(root).read_text(encoding="utf-8"))
        return data if data.get("commit") else None
    except (OSError, json.JSONDecodeError):
        return None


def record_checkpoint(root: Path, ref: str = "HEAD", note: str = "") -> dict:
    sha = (doc_map.git(root, "rev-parse", "--verify", "-q", ref) or "").strip()
    if not sha:
        raise SystemExit(f"cannot resolve {ref!r} to a commit")
    data = {"commit": sha, "recorded": dt.datetime.now().isoformat(timespec="seconds"), "note": note}
    p = checkpoint_path(root)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
    return data


def untracked_as_diff(root: Path) -> str:
    out = doc_map.git(root, "ls-files", "--others", "--exclude-standard") or ""
    parts = []
    for rel in out.splitlines():
        if not rel or rel.startswith(doc_map.CACHE_DIR + "/"):
            continue
        try:
            data = (root / rel).read_bytes()
        except OSError:
            continue
        if b"\0" in data[:4096] or len(data) > doc_map.MAX_SOURCE_BYTES:
            parts.append(f"diff --git a/{rel} b/{rel}\nnew file mode 100644\nBinary files /dev/null and b/{rel} differ\n")
            continue
        lines = data.decode("utf-8", "replace").splitlines()
        parts.append(f"diff --git a/{rel} b/{rel}\nnew file mode 100644\n--- /dev/null\n+++ b/{rel}\n"
                     f"@@ -0,0 +1,{len(lines)} @@\n" + "".join(f"+{l}\n" for l in lines))
    return "".join(parts)


def collect(root: Path, diff_file: str | None = None, rev_range: str | None = None, since: str | None = None,
            message: str = "") -> dict:
    """The change to judge: its diff, the messages that describe it and where it came from."""
    messages = [message] if message else []
    if diff_file:
        text = sys.stdin.read() if diff_file == "-" else Path(diff_file).read_text(encoding="utf-8", errors="replace")
        return {"source": f"diff {diff_file}", "base": None, "diff": text, "messages": messages}
    if not doc_map.is_git(root):
        raise SystemExit("not a git repository: pass the change with --diff FILE")
    if rev_range:
        diff = doc_map.git(root, "diff", "-M", "--no-color", "--no-ext-diff", rev_range)
        if diff is None:
            raise SystemExit(f"git cannot diff {rev_range!r}")
        log = doc_map.git(root, "log", "--format=%s%n%b", rev_range.replace("...", "..")) or ""
        return {"source": f"range {rev_range}", "base": re.split(r"\.\.\.?", rev_range)[0], "diff": diff,
                "messages": messages + [log.strip()]}
    base, source = since, f"since {since}" if since else ""
    if not base:
        cp = read_checkpoint(root)
        if cp and doc_map.git(root, "cat-file", "-e", cp["commit"] + "^{commit}") is not None:
            base, source = cp["commit"], f"since checkpoint {cp['commit'][:10]} ({cp['recorded']})"
    if not base:
        if doc_map.git(root, "rev-parse", "--verify", "-q", "HEAD~1"):
            base, source = "HEAD~1", "last commit (no checkpoint yet)"
        elif doc_map.head(root):
            base, source = EMPTY_TREE, "first commit (no checkpoint yet)"
        else:
            base, source = EMPTY_TREE, "uncommitted files (no commits yet)"
    diff = (doc_map.git(root, "diff", "-M", "--no-color", "--no-ext-diff", base) or "") + untracked_as_diff(root)
    log = doc_map.git(root, "log", "--format=%s%n%b", f"{base}..HEAD") if base != EMPTY_TREE else \
        doc_map.git(root, "log", "--format=%s%n%b")
    return {"source": source + " + working tree", "base": base, "diff": diff,
            "messages": messages + [(log or "").strip()]}


# --------------------------------------------------------------------------- classification

def _matches(patterns, lines) -> list[str]:
    out = []
    for line in lines:
        for p in patterns:
            out += [m.group(1) for m in p.finditer(line)]
    return list(dict.fromkeys(out))


def _defs(lines) -> list[str]:
    out = []
    for line in lines:
        for p in PUBLIC_DEF:
            m = p.match(line)
            if m and not m.group(1).startswith("_"):
                out.append(m.group(1))
                break
    return list(dict.fromkeys(out))


def _deps(fc: FileChange, lines) -> list[str]:
    name = Path(fc.path).name.lower()
    out = []
    for line in lines:
        s = line.strip()
        if not s or s.startswith(("#", "//", "<!--")) or re.match(r"^\"?(name|version|description|main|scripts|private|license)\"?\s*[:=]", s):
            continue
        if name.startswith("requirements") or name.endswith(".txt"):
            m = DEP_LINE[0].match(s)
            if m and not s.startswith("-"):
                out.append(m.group(1))
            continue
        for p in DEP_LINE[1:]:
            m = p.search(s)
            if m:
                out.append(m.group(1))
                break
    return list(dict.fromkeys(out))


def _imports(lines) -> list[str]:
    out = []
    for line in lines:
        for p in IMPORT:
            m = p.search(line)
            if m:
                out.append(m.group(1))
                break
    return out


def _literal_changes(fc: FileChange, renamed: set[str] = frozenset()) -> list[str]:
    """Lines whose code stayed the same but a literal changed: `timeout=30` -> `timeout=60`. Literals that are
    the names of settings, options or routes the change renames (`renamed`) are renames, not new values."""
    shape = lambda l: LITERAL.sub("§", l).strip()  # noqa: E731
    added = {shape(a): a for a in fc.added if LITERAL.search(a)}
    out = []
    for r in fc.removed:
        if not LITERAL.search(r):
            continue
        a = added.get(shape(r))
        if a is None or a.strip() == r.strip():
            continue
        pairs = [(o, n) for o, n in zip(LITERAL.findall(r), LITERAL.findall(a)) if o != n]
        if all(o.strip("\"'") in renamed for o, _ in pairs):
            continue
        out.append(f"`{r.strip()[:80]}` → `{a.strip()[:80]}`")
    return out



def distinctive_tokens(lines) -> set[str]:
    toks = set()
    for line in lines:
        for t in doc_map.TOKEN.findall(line):
            if t.lower() in KEYWORDS or len(t) < 3:
                continue
            toks.add(t)
        for s in re.findall(r"[\"']([A-Za-z_][\w.\-]{2,40})[\"']", line):
            toks.add(s)
    return toks


CLI_LIBS = re.compile(r"argparse|ArgumentParser|\bclick\b|typer|commander|yargs|clikt|picocli|cobra|flag\.Parse|"
                      r"CommandLine|System\.CommandLine|optparse|getopt|docopt|sys\.argv|process\.argv|args\[")


def defines_cli(root: Path | None, fc: FileChange) -> bool:
    """Does the file parse its own command line? Only then is any quoted `--flag` in it an option of the
    project (elsewhere it is usually an argument passed to another program)."""
    text = "\n".join(fc.added + fc.removed)
    if root is not None:
        try:
            text += (root / fc.path).read_text(encoding="utf-8", errors="replace")
        except OSError:
            pass
    return bool(CLI_LIBS.search(text))


def classify(fc: FileChange, kinds: dict[str, str], root: Path | None = None) -> None:
    path, low = fc.path, fc.path.lower()
    name = Path(low).name
    if fc.path in kinds or doc_map.doc_kind(fc.path):
        fc.labels, fc.evidence = ["docs-only"], [f"documentation file ({fc.status})"]
        return
    if doc_map.is_test(path):
        fc.labels, fc.evidence = ["test-only"], [f"test code ({fc.status})"]
        return
    labels, ev = [], []
    if name in MANIFESTS or name.endswith((".csproj", ".fsproj")) or re.match(r"requirements[\w\-]*\.txt$", name):
        dev_file = bool(re.search(r"(^|[-_.])(dev|test|tests|lint|docs)([-_.]|$)", name))
        added, removed = _deps(fc, fc.added), _deps(fc, fc.removed)
        new = [d for d in added if d not in removed]
        gone = [d for d in removed if d not in added]
        if new:
            labels.append("new dependency")
            test_only = dev_file or all(TEST_DEP.search(l) for l in fc.added if any(d in l for d in new))
            ev.append(("adds development/test dependency " if test_only else "adds dependency ") + ", ".join(f"`{d}`" for d in new[:6]))
        if gone:
            labels.append("new dependency")
            ev.append("removes dependency " + ", ".join(f"`{d}`" for d in gone[:6]))
        if not new and not gone and (fc.added or fc.removed):
            if dev_file:
                labels.append("refactor/internal")
                ev.append("changes development/test tool versions only")
            else:
                labels.append("new dependency")
                ev.append("changes dependency versions or build settings")
        fc.labels, fc.evidence = list(dict.fromkeys(labels)), ev
        return
    if OPS_PATTERNS.search(low):
        labels.append("operational change")
        ev.append(f"deployment/CI/migration file ({fc.status})")
    elif CONFIG_FILE.search(low):
        labels.append("config change")
        keys_add = [m.group(1) for l in fc.added for m in [re.match(r"^\s*([\w.\-]+)\s*[:=]", l)] if m]
        keys_rem = [m.group(1) for l in fc.removed for m in [re.match(r"^\s*([\w.\-]+)\s*[:=]", l)] if m]
        new_keys = [k for k in keys_add if k not in keys_rem]
        gone_keys = [k for k in keys_rem if k not in keys_add]
        ev.append(f"configuration file ({fc.status})"
                  + (f"; new keys {', '.join(f'`{k}`' for k in new_keys[:6])}" if new_keys else "")
                  + (f"; removed keys {', '.join(f'`{k}`' for k in gone_keys[:6])}" if gone_keys else ""))

    cfg_new = [k for k in _matches(CONFIG_READ, fc.added) if k not in _matches(CONFIG_READ, fc.removed)]
    cfg_gone = [k for k in _matches(CONFIG_READ, fc.removed) if k not in _matches(CONFIG_READ, fc.added)]
    if cfg_new or cfg_gone:
        labels.append("config change")
        if cfg_new:
            ev.append("reads new setting(s) " + ", ".join(f"`{k}`" for k in cfg_new[:6]))
        if cfg_gone:
            ev.append("stops reading setting(s) " + ", ".join(f"`{k}`" for k in cfg_gone[:6]))
    cli_patterns = CLI_OPTION if defines_cli(root, fc) else CLI_OPTION[:-1]
    opt_add, opt_rem = _matches(cli_patterns, fc.added), _matches(cli_patterns, fc.removed)
    cmd_add, cmd_rem = _matches(CLI_COMMAND, fc.added), _matches(CLI_COMMAND, fc.removed)
    new_opts = [o for o in opt_add + cmd_add if o not in opt_rem + cmd_rem]
    gone_opts = [o for o in opt_rem + cmd_rem if o not in opt_add + cmd_add]
    if new_opts or gone_opts:
        labels.append("cli change")
        if new_opts:
            ev.append("new command-line option(s)/command(s) " + ", ".join(f"`{o}`" for o in new_opts[:6]))
        if gone_opts:
            ev.append("removed/renamed option(s)/command(s) " + ", ".join(f"`{o}`" for o in gone_opts[:6]))
    r_add, r_rem = _matches(ROUTE, fc.added), _matches(ROUTE, fc.removed)
    new_routes, gone_routes = [r for r in r_add if r not in r_rem], [r for r in r_rem if r not in r_add]
    d_add, d_rem = _defs(fc.added), _defs(fc.removed)
    new_defs, gone_defs = [d for d in d_add if d not in d_rem], [d for d in d_rem if d not in d_add]
    if new_routes or gone_routes or gone_defs:
        labels.append("api change")
        if new_routes:
            ev.append("new route(s) " + ", ".join(f"`{r}`" for r in new_routes[:6]))
        if gone_routes:
            ev.append("removed route(s) " + ", ".join(f"`{r}`" for r in gone_routes[:6]))
        if gone_defs:
            ev.append("removes or renames public definition(s) " + ", ".join(f"`{d}`" for d in gone_defs[:6]))
    if new_defs:
        ev.append("adds public definition(s) " + ", ".join(f"`{d}`" for d in new_defs[:6]))
    imp_add, imp_rem = _imports(fc.added), _imports(fc.removed)
    infra_new = [i for i in imp_add if INFRA.match(i) and i not in imp_rem]
    infra_gone = [i for i in imp_rem if INFRA.match(i) and i not in imp_add]
    if infra_new or infra_gone:
        labels.append("architectural decision")
        if infra_new:
            ev.append("starts using infrastructure " + ", ".join(f"`{i}`" for i in infra_new[:4]))
        if infra_gone:
            ev.append("stops using infrastructure " + ", ".join(f"`{i}`" for i in infra_gone[:4]))
    parts = set(low.split("/")[:-1])
    if parts & DOMAIN_DIRS:
        types_new = [m.group(1) for l in fc.added for m in [TYPE_DEF.match(l)] if m]
        types_old = {m.group(1) for l in fc.removed for m in [TYPE_DEF.match(l)] if m}
        terms = [t for t in dict.fromkeys(types_new) if t not in types_old and not TECHNICAL_SUFFIX.search(t)]
        if terms:
            labels.append("new domain term")
            ev.append("new domain type(s) " + ", ".join(f"`{t}`" for t in terms[:6]))
    lits = _literal_changes(fc, set(cfg_gone + gone_opts + gone_routes))
    if lits:
        labels.append("behaviour change")
        ev.append("changes value(s): " + "; ".join(lits[:3]))
    if fc.status == "added" and new_defs and not labels:
        labels.append("user-visible feature" if not doc_map.is_test(path) else "test-only")
        ev.append("new source file")
    if not labels:
        labels.append("refactor/internal")
        ev.append("code change with no new option, setting, route, dependency or public definition removed")
    fc.labels, fc.evidence = list(dict.fromkeys(labels)), ev


# --------------------------------------------------------------------------- mapping to documents

@dataclass
class Candidate:
    doc: str
    kind: str
    action: str = "update"
    sections: list[str] = field(default_factory=list)
    reasons: list[str] = field(default_factory=list)
    score: int = 0

    @property
    def confidence(self) -> str:
        return "high" if self.score >= 3 else "medium" if self.score == 2 else "low"


def where(doc: dict | None) -> dict:
    """Where a candidate lives, for the proposal: the repository, or an external page and its link."""
    if not doc or doc.get("location", "repo") == "repo":
        return {"location": "repo"}
    ext = doc.get("external") or {}
    return {"location": doc["location"], "source": ext.get("source"), "url": ext.get("url"), "page_id": ext.get("id"),
            "snapshot_file": ext.get("snapshot_file")}


def doc_text(root: Path, doc: dict) -> str:
    """The text of a document: from the repository, or as read from an external source into the map."""
    if doc.get("location", "repo") != "repo":
        return doc.get("text") or ""
    return (root / doc["path"]).read_text(encoding="utf-8", errors="replace")


def _section_hits(doc: dict, pattern: str) -> list[str]:
    rx = re.compile(pattern, re.I)
    return [h for h in doc["headings"][1:] if rx.search(h) and not re.search(r"red flags?|banderas rojas", h, re.I)][:3]


def _old_literal_mentions(root: Path, doc: dict, fc: FileChange) -> list[str]:
    """Lines of the document that state a value the change replaced, next to a word of the same setting."""
    hits = []
    try:
        text = doc_text(root, doc)
    except OSError:
        return hits
    shape = lambda l: LITERAL.sub("§", l).strip()  # noqa: E731
    added = {shape(a): a for a in fc.added}
    for r in fc.removed:
        a = added.get(shape(r))
        if a is None or a.strip() == r.strip():
            continue
        old_lits = [x.strip("\"'") for x in LITERAL.findall(r)]
        new_lits = [x.strip("\"'") for x in LITERAL.findall(a)]
        words = [w.lower() for w in re.split(r"[_\W\d]+|(?<=[a-z])(?=[A-Z])", r) if len(w) >= 4
                 and w.lower() not in KEYWORDS]
        for o, n in zip(old_lits, new_lits):
            if o == n or not o:
                continue
            for line in text.splitlines():
                low = line.lower()
                if re.search(rf"(?<![\w.]){re.escape(o)}(?![\w.])", line) and any(w in low for w in words):
                    hits.append(f"states `{o}` (now `{n}`): “{line.strip()[:90]}”")
                    break
    return hits


def candidates(root: Path, m: dict, changes: list[FileChange], messages: str,
               present: set[str] | None = None) -> list[Candidate]:
    """Documents the change may affect. `present`: tokens still found in the project's code after the change
    (a removed token that still exists elsewhere is not gone)."""
    docs = {d["path"]: d for d in m["docs"]}
    by_ref: dict[str, list[str]] = {}
    for d in m["docs"]:
        for r in d["code_refs"]:
            by_ref.setdefault(r, []).append(d["path"])
    out: dict[str, Candidate] = {}
    eligible = {k for k, d in docs.items() if d["kind"] not in ("journal",)}

    def add(path: str, reason: str, score: int, action: str = "update", sections=()):
        if path not in eligible:
            return
        c = out.setdefault(path, Candidate(doc=path, kind=docs[path]["kind"]))
        if reason not in c.reasons:
            c.reasons.append(reason)
        c.score = max(c.score, score)
        if action != "update" and c.action == "update":
            c.action = action
        for s in sections:
            if s not in c.sections:
                c.sections.append(s)

    code = [c for c in changes if not ({"docs-only", "test-only"} & set(c.labels))]
    labels = {l for c in code for l in c.labels}
    if BUG_WORDS.search(messages) and code:
        labels.add("bug fix")
    if FEATURE_WORDS.search(messages) and labels & {"cli change", "api change", "config change"}:
        labels.add("user-visible feature")

    removed = set().union(*(distinctive_tokens(c.removed) for c in code)) if code else set()
    added = set().union(*(distinctive_tokens(c.added) for c in code)) if code else set()
    gone = {t for t in removed - added if doc_map.distinctive(t) or t.startswith("--") or "." in t or "-" in t}
    if present is not None:
        gone = {t for t in gone if t not in present}
    # Options, settings and routes the code no longer declares or reads are gone even when the same word is
    # still used inside the code for something else.
    gone |= {o for c in code for o in _matches(CLI_OPTION + CLI_COMMAND + CONFIG_READ + ROUTE, c.removed)} - \
        {o for c in code for o in _matches(CLI_OPTION + CLI_COMMAND + CONFIG_READ + ROUTE, c.added)}
    moved = {c.old_path: c.path for c in changes if c.old_path}
    deleted = {c.path for c in changes if c.status == "deleted"}

    for path, d in docs.items():
        if path not in eligible or d["kind"] in ("changelog", "adr"):
            continue
        mentioned = {i["name"] for i in d["mentions"]["identifiers"]} | set(d["mentions"]["in_code_blocks"])
        try:
            raw = doc_text(root, d)
        except OSError:
            raw = ""
        parsed = doc_map.parse_doc(raw)
        code_text = "\n".join(s["text"] for s in parsed["spans"]) + "\n" + parsed["blocks"]
        hit = sorted(t for t in gone if t in mentioned
                     or re.search(rf"(?<![\w-]){re.escape(t)}(?![\w-])", code_text)
                     or (t.startswith("--") and re.search(rf"(?<![\w-]){re.escape(t)}(?![\w-])", raw)))
        if hit:
            add(path, "mentions " + ", ".join(f"`{t}`" for t in hit[:5]) + ", which this change removes or renames", 3)
        for p in d["mentions"]["paths"]:
            target = p["resolved"] or p["path"]
            if target in moved or p["path"] in moved:
                add(path, f"mentions `{p['path']}`, now `{moved.get(target) or moved.get(p['path'])}`", 3)
            elif target in deleted or p["path"] in deleted:
                add(path, f"mentions `{p['path']}`, which this change deletes", 3)
        for c in code:
            if c.status == "modified" and "behaviour change" in c.labels:
                for h in _old_literal_mentions(root, d, c):
                    add(path, h, 3)

    for c in code:
        user = set(c.labels) & (USER_FACING | {"architectural decision"})
        for path in by_ref.get(c.path, []) + by_ref.get(c.old_path or "", []):
            if path not in eligible or docs[path]["kind"] in ("changelog", "adr", "glossary"):
                continue
            if user:
                secs = [s for l in user for s in _section_hits(docs[path], SECTION_HINTS.get(l, "$^"))]
                add(path, f"documents `{c.path}`, which has a {', '.join(sorted(user))}", 2, sections=secs)

    def by_kind(kind):
        return [d for d in docs.values() if d["kind"] == kind]

    readmes = [d for d in docs.values() if d["kind"] == "readme"]
    for label, kinds_ in (("cli change", ("reference", "readme")), ("config change", ("reference", "readme", "runbook")),
                          ("api change", ("reference",)), ("new dependency", ("readme", "contributing")),
                          ("operational change", ("runbook", "readme", "contributing")),
                          ("bug fix", ("readme", "guide", "reference", "runbook", "module-readme")),
                          ("behaviour change", ("reference",)), ("user-visible feature", ("readme",))):
        if label not in labels:
            continue
        pattern = SECTION_HINTS[label]
        for d in docs.values():
            if d["kind"] not in kinds_:
                continue
            secs = _section_hits(d, pattern)
            name_hit = re.search(pattern, Path(d["path"]).stem, re.I)
            if label == "bug fix":
                if secs and _shares_words(root, d, secs, messages, changes):
                    add(d["path"], f"has a “{secs[0]}” section that may describe what this fix resolves", 2, sections=secs)
                continue
            if label == "new dependency" and not any(_is_runtime_dep(e) for c in code if "new dependency" in c.labels for e in c.evidence):
                if d["kind"] != "contributing":
                    continue
            if secs or (name_hit and d["kind"] == "reference"):
                add(d["path"], f"{label}: its “{(secs or [d['title']])[0]}” section covers this", 2, sections=secs)
            elif d["kind"] == "readme" and label in ("new dependency", "user-visible feature"):
                add(d["path"], f"{label}: the README is where readers look first", 1)

    if "architectural decision" in labels:
        adrs = by_kind("adr")
        if adrs:
            folder = str(Path(adrs[0]["path"]).parent.as_posix())
            out[folder + "/"] = Candidate(doc=folder + "/", kind="adr", action="new ADR (only if this is a real decision)",
                                          reasons=["architectural decision: " + "; ".join(
                                              e for c in code if "architectural decision" in c.labels for e in c.evidence
                                              if "infrastructure" in e)[:200]],
                                          score=2)
        for d in docs.values():
            if d["kind"] == "architecture":
                add(d["path"], "architectural decision: the architecture description may need it", 1)
    if "new domain term" in labels:
        terms = [e for c in code if "new domain term" in c.labels for e in c.evidence]
        for d in by_kind("glossary"):
            text = doc_text(root, d).lower()
            names = list(dict.fromkeys(re.findall(r"`([A-Z]\w+)`", " ".join(terms))))
            missing = [n for n in names if n.lower() not in text and _words(n).lower() not in text]
            if missing:
                add(d["path"], "new domain term(s) not in the glossary: " + ", ".join(f"`{n}`" for n in missing),
                    2, action="add entry (ask the user for the meaning)")
    if not any(_is_runtime_dep(e) or e.startswith("changes dependency versions") for c in code for e in c.evidence):
        labels.discard("new dependency")  # development tools are not news for users
    if labels & USER_FACING:
        for d in by_kind("changelog"):
            text = doc_text(root, d)
            removals = any(e.startswith(("stops reading", "removed", "removes")) for c in code for e in c.evidence)
            section = _changelog_section(labels, removals)
            has_unreleased = re.search(r"^#+\s*\[?(unreleased|sin publicar|unpublished)", text, re.I | re.M)
            add(d["path"], f"user-facing change ({', '.join(sorted(labels & USER_FACING))})", 2,
                action=f"add entry under {'Unreleased' if has_unreleased else 'a new Unreleased section'} › {section}")

    for c in list(out.values()):
        if c.doc not in docs:
            continue
        for other in docs[c.doc]["counterparts"]:
            if other not in out:
                add(other, f"language counterpart of `{c.doc}`: keep both in step", c.score, action=c.action,
                    sections=[])
    return sorted(out.values(), key=lambda c: (-c.score, c.doc))


def _words(name: str) -> str:
    return " ".join(re.findall(r"[A-Z][a-z0-9]*|[a-z0-9]+", name))


def _is_runtime_dep(evidence: str) -> bool:
    return evidence.startswith("adds dependency") or evidence.startswith("removes dependency")


def _shares_words(root: Path, doc: dict, sections: list[str], messages: str, changes: list[FileChange]) -> bool:
    """Does a known-issues/limitations section mention something this change is about?"""
    try:
        text = doc_text(root, doc)
    except OSError:
        return False
    body, inside = [], False
    for line in text.splitlines():
        h = doc_map.ATX.match(line)
        if h:
            inside = h.group(2).strip() in sections
            continue
        if inside:
            body.append(line.lower())
    body_text = " ".join(body)
    vocab = set(re.findall(r"[a-záéíóúñ]{5,}", messages.lower()))
    for c in changes:
        for l in c.added + c.removed:
            vocab |= {w.lower() for w in re.findall(r"[A-Za-z]{5,}", l) if w.lower() not in KEYWORDS}
    vocab -= {"return", "import", "should", "would", "which", "there", "their", "these", "value", "values", "change"}
    return sum(1 for w in vocab if w in body_text) >= 2


def _changelog_section(labels: set[str], removals: bool = False) -> str:
    if "bug fix" in labels and not labels & {"user-visible feature", "cli change", "api change", "config change"}:
        return "Fixed"
    if removals:
        return "Changed / Removed (something users rely on was renamed or removed: say what to do)"
    if labels & {"user-visible feature"} or (labels & {"cli change", "api change", "config change"} and "behaviour change" not in labels):
        return "Added (or Changed if something existing changed)"
    return "Changed"


# --------------------------------------------------------------------------- the report

def analyse(root: str | Path, diff_file=None, rev_range=None, since=None, message="", refresh=False,
            write_cache=True, message_file=None, external_files=()) -> dict:
    """The whole analysis of one change. The diff and message files themselves are never candidates."""
    root = Path(root).resolve()
    change = collect(root, diff_file, rev_range, since, message)
    m, reused = doc_map.load_or_build(root, refresh=refresh, write=write_cache, external_files=external_files)
    kinds = {d["path"]: d["kind"] for d in m["docs"]}
    changes = parse_diff(change["diff"])
    changes = [c for c in changes if not c.path.startswith(doc_map.CACHE_DIR + "/")]
    for c in changes:
        classify(c, kinds, root)
    messages = "\n".join(x for x in change["messages"] if x)
    inputs = {str(Path(f).resolve()) for f in (diff_file, message_file) if f and f != "-"}
    files = [f for f in doc_map.project_files(root) if str((root / f).resolve()) not in inputs]
    index, _ = doc_map.source_index(root, files, set(kinds) | {f for f in files if doc_map.doc_kind(f)})
    by_path = {d["path"]: d for d in m["docs"]}
    cands = [c for c in candidates(root, m, changes, messages, set(index))
             if str((root / c.doc).resolve()) not in inputs]
    for c in cands:
        d = by_path.get(c.doc)
        if d and d.get("location", "repo") != "repo":
            c.action = (f"{c.action} — external {d['location']} page: show the exact text and ask; then write it "
                        "through the connector, or hand the user ready-to-paste text and the link")
    code = [c for c in changes if not ({"docs-only", "test-only"} & set(c.labels))]
    labels = sorted({l for c in changes for l in c.labels}, key=LABELS.index)
    if code and BUG_WORDS.search(messages):
        labels = sorted(set(labels) | {"bug fix"}, key=LABELS.index)
    touched = {c.path for c in changes if "docs-only" in c.labels}
    strong = [c for c in cands if c.score >= 2]
    if not changes:
        rec, why = "nothing to judge", "the diff is empty"
    elif strong:
        rec, why = "update docs", f"{len(strong)} document(s) likely affected"
    elif cands:
        rec, why = "review", "only weak signals: read the diff and decide"
    elif not code:
        only = {l for c in changes for l in c.labels}
        rec, why = "no documentation needed", ("only tests changed" if only == {"test-only"} else
                                               "only documentation changed" if only == {"docs-only"} else
                                               "only tests and documentation changed")
    elif set(labels) <= {"refactor/internal", "test-only", "docs-only"}:
        rec, why = "no documentation needed", ("internal change: no option, setting, route, dependency or public "
                                               "definition a reader relies on changed, and no document mentions what it removed")
    elif set(labels) - {"refactor/internal", "test-only", "docs-only"} == {"bug fix"}:
        rec, why = "review", ("bug fix, and the project keeps no changelog and no known-issues section mentions it: "
                              "usually nothing to document — check that no document describes the old, wrong behaviour")
    else:
        rec, why = "review", ("user-facing signals (" + ", ".join(sorted(set(labels) & (USER_FACING | {"architectural decision", "new domain term"})))
                              + ") but no document covers them: decide whether one should")
    return {
        "source": change["source"], "base": change["base"], "map_reused": reused,
        "labels": labels, "recommendation": rec, "why": why,
        "changes": [{"file": c.path, "old_path": c.old_path, "status": c.status, "labels": c.labels,
                     "evidence": c.evidence} for c in changes],
        "candidates": [{"doc": c.doc, "kind": c.kind, "action": c.action, "sections": c.sections,
                        "reasons": c.reasons, "confidence": c.confidence,
                        "already_changed": c.doc in touched, **where(by_path.get(c.doc))} for c in cands],
        "sources_not_seen": [s["name"] for s in m.get("sources", [])
                             if s["type"] != "repo" and (s["status"] == "not seen" or not s["pages"])],
        "messages": messages[:2000],
        "checkpoint": read_checkpoint(root),
    }


def markdown(r: dict) -> str:
    out = [f"# Documentation impact — {r['source']}", ""]
    out.append(f"**Recommendation: {r['recommendation'].upper()}** — {r['why']}.")
    out.append(f"Change: {len(r['changes'])} file(s) · {', '.join(r['labels']) or 'no labels'}")
    out += ["", "| File | Status | Labels | Evidence |", "|---|---|---|---|"]
    for c in r["changes"][:40]:
        name = f"`{c['old_path']}` → `{c['file']}`" if c["old_path"] else f"`{c['file']}`"
        out.append(f"| {name} | {c['status']} | {', '.join(c['labels'])} | {'; '.join(c['evidence'])[:160]} |")
    if len(r["changes"]) > 40:
        out.append(f"| … {len(r['changes']) - 40} more | | | |")
    out.append("")
    if r["candidates"]:
        out += ["| Document | Action | Sections | Why | Confidence |", "|---|---|---|---|---|"]
        for c in r["candidates"]:
            mark = " (already changed here)" if c.get("already_changed") else ""
            if c.get("location", "repo") != "repo":
                mark += f" — {c['location']}" + (f" [link]({c['url']})" if c.get("url") else "")
            out.append(f"| `{c['doc']}`{mark} | {c['action']} | {', '.join(c['sections']) or '—'} | "
                       f"{'; '.join(c['reasons'])[:220]} | {c['confidence']} |")
        out.append("")
    if r.get("sources_not_seen"):
        out.append(f"Sources not seen (no pages in the map): {', '.join(r['sources_not_seen'])} — documentation there "
                   "was not checked.")
    out.append("Heuristics only: read the diff and each document before proposing anything, and ask before editing.")
    return "\n".join(out) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root", nargs="?", default=".", help="project root (default: current folder)")
    src = ap.add_mutually_exclusive_group()
    src.add_argument("--diff", metavar="FILE", help="a unified diff file ('-' for stdin)")
    src.add_argument("--range", dest="rev_range", metavar="A..B", help="a commit range")
    src.add_argument("--since", metavar="REF", help="from REF to the working tree")
    ap.add_argument("--message", default="", help="what the change is for (e.g. the commit message or task)")
    ap.add_argument("--message-file", help="read --message from a file")
    ap.add_argument("--external", metavar="FILE", action="append", default=[],
                    help="external pages read through a connector (JSON), as for doc_map.py")
    ap.add_argument("--json", metavar="FILE", help="write the result as JSON to FILE ('-' for stdout)")
    ap.add_argument("--refresh", action="store_true", help="rebuild the documentation map")
    ap.add_argument("--no-write", action="store_true", help="do not write the documentation map cache")
    ap.add_argument("--record-checkpoint", nargs="?", const="HEAD", metavar="REF",
                    help="record REF (default HEAD) as the point up to which the documentation is settled, and exit")
    ap.add_argument("--note", default="", help="note stored with the checkpoint")
    args = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    root = Path(args.root).resolve()
    if args.record_checkpoint:
        data = record_checkpoint(root, args.record_checkpoint, args.note)
        print(f"checkpoint: {data['commit'][:10]} recorded in {checkpoint_path(root).relative_to(root).as_posix()}")
        return 0
    message = args.message
    if args.message_file:
        message = (message + "\n" + Path(args.message_file).read_text(encoding="utf-8", errors="replace")).strip()
    r = analyse(root, args.diff, args.rev_range, args.since, message, args.refresh, not args.no_write,
                message_file=args.message_file, external_files=args.external)
    if args.json == "-":
        print(json.dumps(r, indent=1, ensure_ascii=False))
        return 0
    if args.json:
        Path(args.json).write_text(json.dumps(r, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(markdown(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
