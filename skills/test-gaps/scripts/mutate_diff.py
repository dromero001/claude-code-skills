"""Mutation check scoped to a change: does any test fail when a changed line is made wrong?

    python mutate_diff.py <project> --diff CHANGE.diff --dry-run          # list the mutants, run nothing
    python mutate_diff.py <project> --diff CHANGE.diff                    # test command detected
    python mutate_diff.py <project> --git main...HEAD --test-cmd "python -m pytest -x -q tests/unit"
    python mutate_diff.py <project> --git HEAD --max-mutants 40 --timeout 120 --json mutants.json

Small classic mutations are applied only to the lines the diff added: comparison boundaries (< <=), equality
and identity flips, negated conditions, and/or swaps, returned values replaced by a constant, removed call
statements, removed raise/throw statements, arithmetic operator swaps and integer constants moved by one. Each mutant is applied alone to a
throw-away copy of the project (never to the project itself), the tests run with a timeout, and the copy is
restored before the next one and deleted at the end. A mutant the tests do not notice (SURVIVED) is a
behaviour of the change that no test pins down - or an equivalent mutant, which a person has to judge.

Exit code: 0 no mutant survived, 1 some survived, 2 could not run (no changed code, tests red before any
mutation, bad arguments). Python 3 standard library only.
"""

from __future__ import annotations

import argparse
import fnmatch
import importlib.util
import json
import os
import re
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time
from dataclasses import asdict, dataclass, field

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import diffscope as ds  # noqa: E402

S = ds.STRING

HINTS = {
    "boundary": "a test with the value exactly at this boundary (both sides equal), asserting which side it falls on",
    "equality": "a test where this comparison is true and one where it is false, each asserting its own outcome",
    "negate-condition": "tests for both branches of this condition, each asserting what that branch does",
    "and-or": "a case where exactly one operand is true, asserting the outcome",
    "return-value": "a test asserting the exact value returned here (not only that something was returned)",
    "remove-call": "a test asserting the effect of this call (the state it changes, the message it sends, the record it writes)",
    "remove-raise": "a test that triggers this error and asserts it (its type, and that nothing was changed or sent)",
    "arithmetic": "a test asserting the exact computed value, with operands for which the two operators differ",
    "constant": "a test asserting the exact value this constant produces, or the limit it sets (at the value and its neighbour)",
}

OPERATOR_ORDER = ["boundary", "equality", "negate-condition", "and-or", "return-value", "remove-call",
                  "remove-raise", "arithmetic", "constant"]


@dataclass
class Mutant:
    id: int
    file: str
    line: int
    col: int
    operator: str
    original: str        # the source line before
    mutated: str         # the source line after
    change: str          # short "a -> b"
    function: str
    hint: str
    status: str = "pending"   # killed | survived | timeout | invalid | pending
    seconds: float | None = None
    output_tail: str = ""


# ---------------------------------------------------------------------------------------------- generation


def _balanced(s: str) -> bool:
    d = 0
    for c in s:
        if c in "([{":
            d += 1
        elif c in ")]}":
            d -= 1
            if d < 0:
                return False
    return d == 0


def _match_paren(s: str, i: int) -> int:
    d = 0
    for j in range(i, len(s)):
        if s[j] == "(":
            d += 1
        elif s[j] == ")":
            d -= 1
            if d == 0:
                return j
    return -1


def _top_level(m: str) -> str:
    """The text with everything inside brackets removed."""
    out, d = [], 0
    for c in m:
        if c in "([{":
            d += 1
        elif c in ")]}":
            d -= 1
        elif d == 0:
            out.append(c)
    return "".join(out)


def _single_negation(cond: str, lang: str) -> bool:
    """`not x` / `!x(...)`: one negation of one operand, so removing it negates the whole condition."""
    c = cond.strip()
    if lang == "python":
        if not c.startswith("not "):
            return False
        rest = _top_level(c[4:])
        return not re.search(r"\b(and|or|if|else)\b", rest)
    if not c.startswith("!") or c.startswith("!="):
        return False
    return re.fullmatch(r"[\w$.?!\s" + S + r"]*", _top_level(c[1:])) is not None


def _top_level_assign(m: str) -> bool:
    d = 0
    for i, c in enumerate(m):
        if c in "([{":
            d += 1
        elif c in ")]}":
            d -= 1
        elif c == "=" and d == 0:
            prev = m[i - 1] if i else ""
            nxt = m[i + 1] if i + 1 < len(m) else ""
            if prev not in "=!<>" and nxt not in "=>":
                return True
    return False


_PRIMITIVE_ZERO = {
    "java": {"int": "0", "long": "0", "short": "0", "byte": "0", "double": "0", "float": "0", "char": "0",
             "boolean": "false"},
    "csharp": {"int": "0", "long": "0", "short": "0", "byte": "0", "double": "0", "float": "0", "decimal": "0m",
               "bool": "false", "uint": "0", "ulong": "0"},
    "kotlin": {"Int": "0", "Long": "0L", "Short": "0", "Byte": "0", "Double": "0.0", "Float": "0f",
               "Boolean": "false", "Unit": None},
}


def _return_replacement(expr: str, lang: str, decl: str) -> str | None:
    e = expr.strip()
    t, f = ("True", "False") if lang == "python" else ("true", "false")
    if e == t:
        return f
    if e == f:
        return t
    if re.fullmatch(r"-?\d+", e):
        return "1" if e == "0" else "0"
    boolean_ops = r"(==|!=|<=|>=|\s<\s|\s>\s|&&|\|\||\band\b|\bor\b|^not\b|^!)"
    if re.search(boolean_ops, e):
        return f"not ({e})" if lang == "python" else f"!({e})"
    if lang == "python":
        return None if e == "None" else "None"
    if lang in ("js", "ts"):
        return None if e in ("null", "undefined") else "null"
    if e == "null":
        return None
    if lang == "kotlin":
        m = re.search(r"\)\s*:\s*([\w.]+)(\??)", decl)
        if m and not m.group(2) and m.group(1) in _PRIMITIVE_ZERO["kotlin"]:
            return _PRIMITIVE_ZERO["kotlin"][m.group(1)]
        return "null"
    m = re.search(r"\b(\w+)\s+\w+\s*\(", decl)   # Java / C#: the type before the method name
    if m and m.group(1) in _PRIMITIVE_ZERO[lang]:
        return _PRIMITIVE_ZERO[lang][m.group(1)]
    return "null"


def mutations_for_line(src: str, masked: str, lang: str, decl: str = "", next_line: str = "") -> list[tuple]:
    """(col, operator, mutated line, change) for one source line; `masked` is the same line with strings and
    comments masked. Deterministic: sorted by operator order, then column."""
    out: list[tuple] = []
    stripped = masked.strip()
    if not stripped or stripped.startswith("@"):   # blank, comment only, decorator or annotation
        return out
    if lang == "csharp" and stripped.startswith("[") and stripped.endswith("]"):   # attribute
        return out
    if re.match(r"\s*(?:export\s+)?(?:import|package|using|from\s+[\w.]+\s+import)\b", masked):
        return out

    def sub(a: int, b: int, rep: str, op: str, change: str | None = None):
        orig = src[a:b]
        out.append((a, op, src[:a] + rep + src[b:], change or f"{orig.strip()} -> {rep.strip()}"))

    # comparison boundaries (spaced, so generics, arrows and shifts are left alone)
    for m in re.finditer(r"(?<=\s)(<=|>=|<|>)(?=\s)", masked):
        rep = {"<": "<=", "<=": "<", ">": ">=", ">=": ">"}[m.group(1)]
        sub(m.start(1), m.end(1), rep, "boundary")
    # equality / identity
    for m in re.finditer(r"(?<![=!<>])(===|!==|==|!=)(?!=)", masked):
        rep = {"==": "!=", "!=": "==", "===": "!==", "!==": "==="}[m.group(1)]
        sub(m.start(1), m.end(1), rep, "equality")
    if lang == "python":
        for m in re.finditer(r"\bis\s+not\b|\bis\b(?!\s+not\b)", masked):
            sub(m.start(), m.end(), "is" if "not" in m.group() else "is not", "equality")
    # negated conditions
    if lang == "python":
        m = re.match(r"(\s*)(if|elif|while)\s+(.+?)\s*:\s*$", masked)
        if m:
            a, b = m.start(3), m.end(3)
            cond = src[a:b]
            if _single_negation(masked[a:b], lang):   # `if not x:` -> `if x:` (also covers "remove not")
                sub(a, b, cond[4:], "negate-condition", f"{m.group(2)} {cond} -> {m.group(2)} {cond[4:]}")
            else:
                sub(a, b, f"not ({cond})", "negate-condition", f"{m.group(2)} {cond} -> {m.group(2)} not ({cond})")
    else:
        for m in re.finditer(r"\b(if|while)\s*\(", masked):
            p = m.end() - 1
            q = _match_paren(masked, p)
            if q > 0 and not _single_negation(masked[p + 1:q], lang):   # `if (!x)`: "remove !" below does it
                cond = src[p + 1:q]
                sub(p + 1, q, f"!({cond})", "negate-condition", f"{m.group(1)} ({cond}) -> {m.group(1)} (!({cond}))")
        for m in re.finditer(r"(?<![\w)\]!=<>])!(?=[\w(])", masked):
            sub(m.start(), m.end(), "", "negate-condition", "remove !")
    if lang == "python":
        lead = re.match(r"\s*(?:if|elif|while)\s+(?=not\s)", masked)
        for m in re.finditer(r"(?<!\bis )\bnot\s+(?!in\b)", masked):
            if lead and m.start() == lead.end() and _single_negation(masked[m.start():].rstrip().rstrip(":"), lang):
                continue   # already the negated condition above
            sub(m.start(), m.end(), "", "negate-condition", "remove not")
    # and / or
    if lang == "python":
        for m in re.finditer(r"\b(and|or)\b", masked):
            sub(m.start(), m.end(), "or" if m.group(1) == "and" else "and", "and-or")
    else:
        for m in re.finditer(r"&&|\|\|", masked):
            sub(m.start(), m.end(), "||" if m.group() == "&&" else "&&", "and-or")
    # returned value
    m = re.match(r"(\s*)return\s+(.+?)\s*(;?)\s*$", masked)
    if m and _balanced(m.group(2)) and not re.search(r"(,|\(|\[|\{|\\|\+|-|\*|/|&&|\|\||\band|\bor)$",
                                                     m.group(2).rstrip()):
        expr = src[m.start(2):m.end(2)]
        rep = _return_replacement(expr, lang, decl)
        if rep is not None and rep != expr.strip():
            sub(m.start(2), m.end(2), rep, "return-value", f"return {expr.strip()} -> return {rep}")
    # removed call statement
    call = re.match(r"(\s*)((?:await\s+)?[\w$.?!\[\]" + S + r"]+\s*(?:<[^<>]*>)?\s*\(.*\)\s*(?:\{.*\})?)\s*(;?)\s*$",
                    masked)
    if call and _balanced(call.group(2)) and not _top_level_assign(call.group(2)):
        first = re.match(r"(?:await\s+)?([\w$]+)", call.group(2))
        head = first.group(1) if first else ""
        keywords = {"return", "if", "while", "for", "switch", "assert", "raise", "throw", "yield", "print", "del",
                    "super", "this", "new", "def", "class", "fun", "elif", "else", "when", "catch", "with", "lambda"}
        continued = next_line.lstrip().startswith((".", "?.", ")", "+", "-", "*", "/", "&&", "||", "and ", "or "))
        needs_semicolon = lang in ("java", "csharp") and not call.group(3)
        if head and head not in keywords and not continued and not needs_semicolon:
            indent = call.group(1)
            rep = {"python": "pass", "kotlin": "Unit"}.get(lang, ";")
            out.append((len(indent), "remove-call", indent + rep, f"remove `{src.strip()}`"))
    # removed raise / throw: the error path disappears
    thrown = re.match(r"(\s*)(raise|throw)\b(.*?)(;?)\s*$", masked)
    if thrown and (thrown.group(2) == "raise") == (lang == "python") and _balanced(thrown.group(3)) \
            and not (lang in ("java", "csharp") and not thrown.group(4)):
        indent = thrown.group(1)
        rep = {"python": "pass", "kotlin": "Unit"}.get(lang, ";")
        out.append((len(indent), "remove-raise", indent + rep, f"remove `{src.strip()}`"))
    # arithmetic (spaced binary operators; string concatenation left alone)
    for m in re.finditer(r"(?<=\s)([+\-*/])(=?)(?=\s)", masked):
        before = masked[:m.start()].rstrip()
        after = masked[m.end():].lstrip()
        if m.group(1) == "+" and (before.endswith(S) or after.startswith(S)):
            continue
        if not before or before[-1] in "=(,[{:" or before.endswith(("return", "yield")):
            continue   # unary
        rep = {"+": "-", "-": "+", "*": "/", "/": "*"}[m.group(1)] + m.group(2)
        sub(m.start(), m.end(), rep, "arithmetic")
    # integer constants moved by one
    for m in re.finditer(r"(?<![\w.$" + S + r"])(\d+)(?![\w.])", masked):
        n = int(m.group(1))
        if m.group(1).startswith("0") and len(m.group(1)) > 1:
            continue
        rep = "1" if n == 0 else "0" if n == 1 else str(n + 1)
        sub(m.start(), m.end(), rep, "constant")
    out.sort(key=lambda t: (OPERATOR_ORDER.index(t[1]), t[0]))
    seen, unique = set(), []
    for t in out:
        if t[2] not in seen and t[2] != src:
            seen.add(t[2])
            unique.append(t)
    return unique


@dataclass
class Plan:
    mutants: list[Mutant]
    total_candidates: int
    lines: int
    files: list[str]
    skipped: list[str] = field(default_factory=list)   # reasons (stale diff, test files, unknown language)


def plan(root: str, changes: dict[str, ds.FileChange], max_mutants: int, operators: set[str] | None = None) -> Plan:
    per_line: list[list[Mutant]] = []
    skipped, files = [], []
    lines = 0
    for path, ch in sorted(changes.items()):
        lang = ds.language_of(path)
        if not lang:
            continue
        if ds.is_test_file(path):
            skipped.append(f"{path}: test file (tests are not mutated)")
            continue
        full = os.path.join(root, path)
        if not os.path.isfile(full) or not ch.added:
            continue
        text = ds.read_text(full).replace("\r\n", "\n")
        src_lines = text.split("\n")
        masked_lines = ds.mask(text, lang).split("\n")
        funcs = ds.functions(text, lang)
        used = False
        for ln, added in sorted(ch.added.items()):
            if ln > len(src_lines) or src_lines[ln - 1].rstrip("\r") != added.rstrip("\r"):
                skipped.append(f"{path}:{ln}: the file does not match the diff here (stale diff?)")
                continue
            f = ds.enclosing(funcs, ln)
            decl = src_lines[f.start - 1] if f else ""
            nxt = src_lines[ln] if ln < len(src_lines) else ""
            muts = []
            for col, op, mutated, change in mutations_for_line(src_lines[ln - 1], masked_lines[ln - 1], lang, decl, nxt):
                if operators and op not in operators:
                    continue
                muts.append(Mutant(id=0, file=path, line=ln, col=col + 1, operator=op, original=src_lines[ln - 1],
                                   mutated=mutated, change=change, function=f.qualname if f else "<module>",
                                   hint=HINTS[op]))
            if muts:
                per_line.append(muts)
                lines += 1
                used = True
        if used:
            files.append(path)
    total = sum(len(m) for m in per_line)
    chosen: list[Mutant] = []
    depth = 0
    while len(chosen) < max_mutants and any(depth < len(m) for m in per_line):
        for muts in per_line:   # round robin over lines: every changed line gets a mutant before any gets two
            if depth < len(muts) and len(chosen) < max_mutants:
                chosen.append(muts[depth])
        depth += 1
    chosen.sort(key=lambda m: (m.file, m.line, OPERATOR_ORDER.index(m.operator), m.col))
    for i, m in enumerate(chosen, 1):
        m.id = i
    return Plan(mutants=chosen, total_candidates=total, lines=lines, files=files, skipped=skipped)


# ---------------------------------------------------------------------------------------------- running

COPY_IGNORE = {".git", ".hg", ".svn", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".gradle",
               ".codegraph"}

INVALID_PATTERNS = re.compile(
    r"SyntaxError|IndentationError|error: cannot find symbol|error: incompatible types|Compilation failure|"
    r"compile\w*(Java|Kotlin|TestJava|TestKotlin) FAILED|^e: |error CS\d{4}|error TS\d{4}|"
    r"Type mismatch|Null can not be a value of a non-null type|incompatible types", re.M)


def detect_test_command(root: str) -> list[str] | str | None:
    def has(name):
        return os.path.exists(os.path.join(root, name))

    def contains(name, needle):
        try:
            return needle in ds.read_text(os.path.join(root, name))
        except OSError:
            return False

    win = os.name == "nt"
    if has("gradlew") or has("gradlew.bat"):
        return r".\gradlew.bat test" if win else "./gradlew test"
    if has("build.gradle") or has("build.gradle.kts"):
        return "gradle test"
    if has("mvnw") or has("mvnw.cmd"):
        return r".\mvnw.cmd -q test" if win else "./mvnw -q test"
    if has("pom.xml"):
        return "mvn -q test"
    if any(f.endswith((".sln", ".csproj")) for f in os.listdir(root)):
        return "dotnet test"
    if has("package.json"):
        try:
            pkg = json.loads(ds.read_text(os.path.join(root, "package.json")))
            script = (pkg.get("scripts") or {}).get("test", "")
        except (OSError, ValueError):
            script = ""
        if script and "no test specified" not in script:
            return "npm test --silent"
    pytest_config = has("pytest.ini") or has("conftest.py") or contains("pyproject.toml", "[tool.pytest") \
        or contains("setup.cfg", "[tool:pytest]") or contains("tox.ini", "[pytest]")
    if pytest_config and importlib.util.find_spec("pytest"):
        return [sys.executable, "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider"]
    if any(True for f in ds.walk_sources(root) if f.endswith(".py")):
        return [sys.executable, "-m", "unittest", "-q", "-f"]
    return None


def run_tests(cmd, cwd: str, timeout: float) -> tuple[int | None, str, float]:
    """(exit code or None on timeout, combined output, seconds). The whole process tree is killed on timeout;
    tests run at below-normal priority so they do not compete with services on the machine."""
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
    kwargs = {}
    if os.name == "nt":
        kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP | 0x00004000   # BELOW_NORMAL_PRIORITY_CLASS
    else:
        kwargs["start_new_session"] = True
        kwargs["preexec_fn"] = lambda: os.nice(5)
    t0 = time.monotonic()
    proc = subprocess.Popen(cmd, cwd=cwd, env=env, shell=isinstance(cmd, str), stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, **kwargs)
    try:
        out, _ = proc.communicate(timeout=timeout)
        code = proc.returncode
    except subprocess.TimeoutExpired:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
        else:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except OSError:
                proc.kill()
        out, _ = proc.communicate()
        code = None
    return code, (out or b"").decode("utf-8", errors="replace"), time.monotonic() - t0


def _tail(text: str, n: int = 12) -> str:
    return "\n".join(text.strip().splitlines()[-n:])


def make_copy(root: str, excludes: list[str], links: list[str]) -> tuple[str, str]:
    """A throw-away copy of the project in the system temp folder: (temp dir, project copy)."""
    tmp = tempfile.mkdtemp(prefix="mutate-diff-")
    dest = os.path.join(tmp, "project")
    link_set = {os.path.normpath(l) for l in links}

    def ignore(d, names):
        rel = os.path.relpath(d, root)
        skip = {n for n in names if n in COPY_IGNORE or any(fnmatch.fnmatch(n, p) for p in excludes)}
        skip |= {n for n in names if os.path.normpath(os.path.join(rel, n)) in link_set}
        return skip

    shutil.copytree(root, dest, ignore=ignore, symlinks=True)
    for l in links:
        src = os.path.join(root, l)
        if not os.path.exists(src):
            continue
        target = os.path.join(dest, l)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        try:
            os.symlink(src, target, target_is_directory=os.path.isdir(src))
        except OSError:
            shutil.copytree(src, target, symlinks=True) if os.path.isdir(src) else shutil.copy2(src, target)
    return tmp, dest


def _remove_tree(path: str) -> None:
    def onerror(func, p, _exc):
        try:
            os.chmod(p, stat.S_IWRITE)
            func(p)
        except OSError:
            pass
    for dirpath, dirnames, filenames in os.walk(path):
        for d in list(dirnames):   # never follow a link into the real project
            full = os.path.join(dirpath, d)
            if os.path.islink(full) or (os.name == "nt" and _is_junction(full)):
                os.unlink(full) if os.path.islink(full) else os.rmdir(full)
                dirnames.remove(d)
    shutil.rmtree(path, onerror=onerror)


def _is_junction(p: str) -> bool:
    try:
        return bool(os.stat(p, follow_symlinks=False).st_file_attributes & 0x400)
    except (OSError, AttributeError):
        return False


def _write_inside(copy_root: str, rel: str, data: bytes, mtime: float) -> None:
    path = os.path.realpath(os.path.join(copy_root, rel))
    if os.path.commonpath([path, os.path.realpath(copy_root)]) != os.path.realpath(copy_root):
        raise RuntimeError(f"refusing to write outside the throw-away copy: {path}")
    with open(path, "wb") as f:
        f.write(data)
    os.utime(path, (mtime, mtime))   # a new timestamp each time, so no build tool trusts a stale cache


def execute(root: str, p: Plan, test_cmd, timeout: float | None, excludes: list[str], links: list[str],
            log=print) -> dict:
    tmp, copy = make_copy(root, excludes, links)
    try:
        code, out, base = run_tests(test_cmd, copy, max(600.0, timeout or 0))
        if code != 0:
            return {"error": "the tests do not pass before any mutation (exit code "
                             f"{'timeout' if code is None else code}); fix them or pass --test-cmd",
                    "baseline_seconds": base, "baseline_tail": _tail(out, 20)}
        per_run = timeout or max(30.0, round(5 * base, 1))
        log(f"baseline: tests pass in {base:.1f} s; timeout per mutant {per_run:.0f} s")
        originals: dict[str, bytes] = {}
        clock = time.time()
        for m in p.mutants:
            path = os.path.join(copy, m.file)
            if m.file not in originals:
                with open(path, "rb") as f:
                    originals[m.file] = f.read()
            raw = originals[m.file]
            crlf = b"\r\n" in raw
            text = raw.decode("utf-8").replace("\r\n", "\n")
            lines = text.split("\n")
            lines[m.line - 1] = m.mutated
            mutated = "\n".join(lines)
            if ds.language_of(m.file) == "python":
                try:
                    compile(mutated, m.file, "exec")
                except SyntaxError as e:
                    m.status, m.output_tail = "invalid", f"SyntaxError: {e.msg}"
                    log(f"  #{m.id} {m.file}:{m.line} {m.change}: invalid (does not parse)")
                    continue
            data = mutated.replace("\n", "\r\n").encode("utf-8") if crlf else mutated.encode("utf-8")
            clock += 2
            _write_inside(copy, m.file, data, clock)
            try:
                code, out, secs = run_tests(test_cmd, copy, per_run)
            finally:
                clock += 2
                _write_inside(copy, m.file, raw, clock)
            m.seconds = round(secs, 2)
            if code is None:
                m.status = "timeout"
            elif code == 0:
                m.status = "survived"
            elif INVALID_PATTERNS.search(out):
                m.status = "invalid"
            else:
                m.status = "killed"
            m.output_tail = _tail(out, 6)
            log(f"  #{m.id} {m.file}:{m.line} {m.change}: {m.status} ({secs:.1f} s)")
        return {"baseline_seconds": round(base, 2), "timeout": per_run}
    finally:
        _remove_tree(tmp)


# ---------------------------------------------------------------------------------------------- report


def render(p: Plan, source: str, test_cmd, run_info: dict | None, max_mutants: int, dry_run: bool) -> str:
    cmd = test_cmd if isinstance(test_cmd, str) else " ".join(
        ["python" if c == sys.executable else c for c in (test_cmd or [])])
    head = (f"mutate_diff: {len(p.mutants)} mutant(s) on {p.lines} changed line(s) in {len(p.files)} file(s) "
            f"({p.total_candidates} possible, budget {max_mutants}); source: {source}")
    out = [head]
    if p.total_candidates > len(p.mutants):
        out.append(f"budget: {p.total_candidates - len(p.mutants)} mutant(s) not run (raise --max-mutants to run them)")
    for s in p.skipped:
        out.append(f"skipped: {s}")
    if dry_run:
        out.append(f"dry run, nothing executed; tests would run with: {cmd or '(none detected: pass --test-cmd)'}")
        for m in p.mutants:
            out.append(f"  #{m.id} {m.file}:{m.line}:{m.col} [{m.operator}] {m.change}   in {m.function}")
        return "\n".join(out)
    out.append(f"tests: {cmd}")
    by = {s: [m for m in p.mutants if m.status == s] for s in ("killed", "survived", "timeout", "invalid")}
    valid = len(by["killed"]) + len(by["survived"]) + len(by["timeout"])
    score = f"{100 * (valid - len(by['survived'])) // valid}%" if valid else "n/a"
    out.append(f"KILLED {len(by['killed'])} | SURVIVED {len(by['survived'])} | TIMEOUT {len(by['timeout'])} | "
               f"INVALID {len(by['invalid'])}   mutation score {score} ({valid - len(by['survived'])}/{valid})")
    if by["survived"]:
        out.append("\nSurviving mutants - the tests still pass with this line made wrong:")
        for i, m in enumerate(by["survived"], 1):
            out.append(f"{i}. {m.file}:{m.line}:{m.col} [{m.operator}] {m.change}   in {m.function}")
            out.append(f"   line: {m.original.strip()}")
            out.append(f"   a test should pin it down: {m.hint}")
        out.append("Judge each one: a real gap (write the test) or an equivalent mutant (same behaviour, say why).")
    else:
        out.append("\nNo mutant survived on the changed lines.")
    if by["timeout"]:
        out.append("Timed out (counted as killed, likely an endless loop): " +
                   ", ".join(f"#{m.id} {m.file}:{m.line}" for m in by["timeout"]))
    if by["invalid"]:
        out.append("Invalid (did not parse or compile, not counted): " +
                   ", ".join(f"#{m.id} {m.file}:{m.line} {m.change}" for m in by["invalid"]))
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("root", nargs="?", default=".")
    src = ap.add_mutually_exclusive_group()
    src.add_argument("--diff", help="unified diff file whose changes are already applied to <root>")
    src.add_argument("--git", nargs="+", metavar="REV", help="arguments for `git diff` (e.g. main...HEAD); default HEAD")
    ap.add_argument("--test-cmd", help="command that runs the tests from the project root (detected if omitted)")
    ap.add_argument("--max-mutants", type=int, default=30, help="budget: at most this many mutants (default 30)")
    ap.add_argument("--timeout", type=float, help="seconds per test run (default: 5 x the baseline run, at least 30)")
    ap.add_argument("--operators", help="comma-separated subset of: " + ",".join(OPERATOR_ORDER))
    ap.add_argument("--exclude", action="append", default=[], metavar="GLOB",
                    help="file or folder names not copied (e.g. 'node_modules' if the tests do not need it)")
    ap.add_argument("--link", action="append", default=[], metavar="DIR",
                    help="folder linked into the copy instead of copied (e.g. node_modules); it must not be mutated")
    ap.add_argument("--dry-run", action="store_true", help="list the mutants, run nothing")
    ap.add_argument("--json", metavar="FILE", help="also write every mutant and its outcome as JSON")
    a = ap.parse_args(argv)
    root = os.path.abspath(a.root)
    ops = {o.strip() for o in a.operators.split(",")} if a.operators else None
    if ops and not ops <= set(OPERATOR_ORDER):
        print(f"mutate_diff: unknown operator(s): {', '.join(sorted(ops - set(OPERATOR_ORDER)))}", file=sys.stderr)
        return 2
    try:
        changes, source = ds.load_diff(root, a.diff, a.git)
    except (OSError, RuntimeError) as e:
        print(f"mutate_diff: {e}", file=sys.stderr)
        return 2
    p = plan(root, changes, a.max_mutants, ops)
    test_cmd = a.test_cmd or detect_test_command(root)
    if a.dry_run or not p.mutants:
        print(render(p, source, test_cmd, None, a.max_mutants, True))
        if not p.mutants:
            print("no mutable changed line: nothing to check" + ("" if changes else " (the diff is empty)"))
        _write_json(a.json, p, source, test_cmd, None)
        return 0 if a.dry_run else 2
    if not test_cmd:
        print("mutate_diff: no test command detected; pass --test-cmd", file=sys.stderr)
        return 2
    info = execute(root, p, test_cmd, a.timeout, a.exclude, a.link, log=lambda s: print(s, flush=True))
    if "error" in info:
        print(f"mutate_diff: {info['error']}\n{info['baseline_tail']}", file=sys.stderr)
        _write_json(a.json, p, source, test_cmd, info)
        return 2
    print()
    print(render(p, source, test_cmd, info, a.max_mutants, False))
    _write_json(a.json, p, source, test_cmd, info)
    return 1 if any(m.status == "survived" for m in p.mutants) else 0


def _write_json(path, p: Plan, source, test_cmd, info) -> None:
    if not path:
        return
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"source": source, "test_cmd": test_cmd if isinstance(test_cmd, str) else test_cmd,
                   "run": info, "total_candidates": p.total_candidates, "skipped": p.skipped,
                   "mutants": [asdict(m) for m in p.mutants]}, f, indent=1)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
