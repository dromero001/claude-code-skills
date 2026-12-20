"""Map a change to its tests: which changed functions some test exercises, and which no test touches.

    python map_tests.py <project> --diff CHANGE.diff
    python map_tests.py <project> --git main...HEAD
    python map_tests.py <project>                      # uncommitted changes (git diff HEAD)
    python map_tests.py <project> --diff d.diff --json map.json

For every function or method the diff touches it reports the test cases whose body calls it (direct), the
test cases that only reach it through one caller (indirect), the test cases that replace it with a mock or
patch (a test that mocks the code under change does not test it), and the changed functions that no test
reaches at all. Heuristics on text, for Python, Java, Kotlin, C#, JavaScript and TypeScript: names, imports
and call sites, not types, so overloads and same-named functions are merged. Python 3 standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import asdict, dataclass, field

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import diffscope as ds  # noqa: E402

GENERIC_NAMES = {"__init__", "__str__", "__repr__", "__eq__", "__hash__", "constructor", "toString", "equals",
                 "hashCode", "main", "init", "setUp", "tearDown", "get", "set", "run", "apply", "invoke", "call"}


@dataclass
class TestCase:
    file: str
    name: str
    start: int
    end: int
    body: str          # code only (strings and comments masked)
    raw: str           # original text, strings included (patch targets are strings)

    @property
    def id(self) -> str:
        return f"{self.file}::{self.name}"


@dataclass
class ChangedFunction:
    file: str
    name: str
    qualname: str
    start: int
    end: int
    changed_lines: list[int]
    direct: list[str] = field(default_factory=list)
    indirect: list[str] = field(default_factory=list)       # "test id (via caller)"
    mocked_in: list[str] = field(default_factory=list)
    status: str = "untested"   # direct | indirect | mocked-only | untested | new-test-only


@dataclass
class Report:
    source: str
    functions: list[ChangedFunction]
    module_level: list[tuple[str, list[int]]]
    changed_tests: dict[str, list[str]]   # test file changed by the diff -> its test cases touched
    other_files: list[str]


# ---------------------------------------------------------------------------------------------- test cases

_JS_TEST = re.compile(r"\b(?:it|test|specify)(?:\.(?:only|each\([^)]*\)|concurrent))?\s*\(\s*([\x01]+)")
_TEST_ANNOTATION = re.compile(r"@(?:Test|ParameterizedTest|RepeatedTest|TestFactory|Property)\b|"
                              r"\[(?:Fact|Theory|Test|TestMethod|TestCase|DataTestMethod)\b")


def test_cases(rel: str, text: str) -> list[TestCase]:
    lang = ds.language_of(rel)
    text = text.replace("\r\n", "\n")
    masked = ds.mask(text, lang)
    lines, mlines = text.split("\n"), masked.split("\n")

    def decorated_from(start):
        """First line of the decorators, annotations or attributes right above a declaration."""
        k = start - 1
        while k > 0 and lines[k - 1].strip().startswith(("@", "[")):
            k -= 1
        return k + 1

    def case(name, start, end):
        top = decorated_from(start)   # a @patch decorator belongs to the test it decorates
        return TestCase(file=rel, name=name, start=start, end=end,
                        body="\n".join(mlines[start - 1:end]), raw="\n".join(lines[top - 1:end]))

    out = []
    if lang in ("js", "ts"):
        offsets = [0]
        for ln in mlines[:-1]:
            offsets.append(offsets[-1] + len(ln) + 1)
        for m in _JS_TEST.finditer(masked):
            name = text[m.start(1) + 1:m.end(1) - 1]
            open_paren = masked.rfind("(", 0, m.start(1))   # the call that takes the name: test.each(...)(name, ...)
            depth, j = 0, open_paren
            while j < len(masked):
                depth += masked[j] == "("
                depth -= masked[j] == ")"
                if depth == 0:
                    break
                j += 1
            start, end = ds._line_of(offsets, m.start()) + 1, ds._line_of(offsets, j) + 1
            out.append(case(name, start, end))
        return out
    for f in ds.functions(text, lang):
        if f.kind == "class":
            continue
        if lang == "python":
            if f.name.startswith("test"):
                out.append(case(f.qualname, f.start, f.end))
            continue
        decl = lines[f.start - 1]
        above = "\n".join(lines[decorated_from(f.start) - 1:f.start - 1]) + "\n" + decl[:decl.find("(")]
        if _TEST_ANNOTATION.search(above):
            out.append(case(f.qualname, f.start, f.end))
    return out


# ---------------------------------------------------------------------------------------------- references


def calls(body: str, name: str) -> bool:
    return re.search(r"(?<![\w$])" + re.escape(name) + r"\s*(?:<[^<>()]*>)?\s*\(", body) is not None


def references(body: str, name: str) -> bool:
    return re.search(r"(?<![\w$])" + re.escape(name) + r"(?![\w$])", body) is not None


def mocks(raw: str, name: str) -> bool:
    """Does this test replace `name` with a test double? (patch targets live in strings, so `raw` is searched)"""
    n = re.escape(name)
    patterns = [
        r"patch(?:\.object)?\s*\([^)]*['\"][\w.]*\b" + n + r"['\"]",            # unittest.mock.patch("m.name")
        r"patch\.object\s*\([^,]+,\s*['\"]" + n + r"['\"]",
        r"(?:jest|vi)\.spyOn\s*\([^,]+,\s*['\"]" + n + r"['\"]\s*\)\s*\.mock",
        r"\b(?:when|given|verify)\s*\([^;]*\." + n + r"\s*\(",                  # Mockito / BDDMockito
        r"\bdoReturn\b[^;]*\.when\([^)]*\)\s*\." + n + r"\s*\(",
        r"\b(?:co)?every\s*\{[^}]*\." + n + r"\s*\(",                            # MockK
        r"\.Setup\s*\(\s*\w+\s*=>\s*\w+\." + n + r"\s*\(",                       # Moq
        r"\." + n + r"\s*\([^;]*\)\s*\.Returns\s*\(",                            # NSubstitute
        r"\b" + n + r"\s*=\s*(?:Mock|MagicMock|AsyncMock|mock|jest\.fn|vi\.fn)\b",
    ]
    return any(re.search(p, raw, re.S) for p in patterns)


# ---------------------------------------------------------------------------------------------- mapping


def build(root: str, changes: dict[str, ds.FileChange], source: str) -> Report:
    all_files = list(ds.walk_sources(root))
    tests: list[TestCase] = []
    test_files = [f for f in all_files if ds.is_test_file(f)]
    for tf in test_files:
        tests.extend(test_cases(tf, ds.read_text(os.path.join(root, tf))))

    changed_funcs: list[ChangedFunction] = []
    module_level: list[tuple[str, list[int]]] = []
    changed_tests: dict[str, list[str]] = {}
    other: list[str] = []
    for path, ch in sorted(changes.items()):
        lang = ds.language_of(path)
        full = os.path.join(root, path)
        if not lang or not os.path.isfile(full):
            other.append(path)
            continue
        text = ds.read_text(full)
        if ds.is_test_file(path):
            touched = [t.name for t in tests if t.file == path and any(t.start <= ln <= t.end for ln in ch.touched)]
            changed_tests[path] = touched
            continue
        funcs = ds.functions(text, lang)
        by_func: dict[tuple, list[int]] = {}
        loose: list[int] = []
        for ln in sorted(ch.touched):
            if ln in ch.added and not ch.added[ln].strip():
                continue   # an added blank line changes nothing
            f = ds.enclosing(funcs, ln)
            if f is None:
                loose.append(ln)
            else:
                by_func.setdefault((f.start, f.end, f.name, f.qualname), []).append(ln)
        for (start, end, name, qual), lns in sorted(by_func.items()):
            changed_funcs.append(ChangedFunction(file=path, name=name, qualname=qual, start=start, end=end,
                                                 changed_lines=lns))
        if loose:
            module_level.append((path, loose))

    sources = {f: ds.read_text(os.path.join(root, f)) for f in all_files if not ds.is_test_file(f)}
    source_funcs: list[tuple[str, ds.Function, str]] = []
    for f, text in sources.items():
        masked_lines = ds.mask(text.replace("\r\n", "\n"), ds.language_of(f)).split("\n")
        for fn in ds.functions(text, ds.language_of(f)):
            if fn.kind != "class":
                source_funcs.append((f, fn, "\n".join(masked_lines[fn.start:fn.end])))

    for cf in changed_funcs:
        name = cf.name
        if name in GENERIC_NAMES or name == "constructor":
            # a constructor is exercised by building the class: look for the class name instead
            name = cf.qualname.split(".")[-2] if "." in cf.qualname else name
        for t in tests:
            if mocks(t.raw, name):
                cf.mocked_in.append(t.id)
            elif calls(t.body, name) or (references(t.body, name) and name not in GENERIC_NAMES):
                cf.direct.append(t.id)
        if not cf.direct:
            callers = [(f, fn) for f, fn, body in source_funcs
                       if fn.name != name and not (f == cf.file and fn.start == cf.start) and calls(body, name)]
            for f, fn in callers:
                for t in tests:
                    if calls(t.body, fn.name) and not mocks(t.raw, fn.name) and not mocks(t.raw, name):
                        cf.indirect.append(f"{t.id} (via {fn.qualname})")
        cf.indirect = sorted(set(cf.indirect))
        if cf.direct:
            cf.status = "direct"
        elif cf.indirect:
            cf.status = "indirect"
        elif cf.mocked_in:
            cf.status = "mocked-only"
        else:
            cf.status = "untested"
    return Report(source=source, functions=changed_funcs, module_level=module_level, changed_tests=changed_tests,
                  other_files=other)


# ---------------------------------------------------------------------------------------------- output


def _ranges(lines: list[int]) -> str:
    out, start, prev = [], None, None
    for ln in lines:
        if start is None:
            start = prev = ln
        elif ln == prev + 1:
            prev = ln
        else:
            out.append(f"{start}" if start == prev else f"{start}-{prev}")
            start = prev = ln
    if start is not None:
        out.append(f"{start}" if start == prev else f"{start}-{prev}")
    return ",".join(out)


def render(rep: Report, limit: int = 6) -> str:
    out = [f"map_tests: {rep.source}"]
    if rep.changed_tests:
        out.append("Tests changed by the diff:")
        for f, names in rep.changed_tests.items():
            out.append(f"  {f}: {', '.join(names) if names else '(no test case touched)'}")
    loose = dict(rep.module_level)
    for path in sorted({cf.file for cf in rep.functions} | set(loose)):
        out.append(f"\n{path}")
        for cf in (c for c in rep.functions if c.file == path):
            out.append(f"  {cf.qualname} (lines {cf.start}-{cf.end}, changed {_ranges(cf.changed_lines)}) - "
                       f"{cf.status.upper()}")
            for label, items in (("direct", cf.direct), ("indirect", cf.indirect), ("mocked in", cf.mocked_in)):
                if items:
                    shown = items[:limit] + ([f"... {len(items) - limit} more"] if len(items) > limit else [])
                    out.append(f"    {label + ':':10} " + f"\n    {'':10} ".join(shown))
            if cf.status == "untested":
                out.append("    no test calls it, directly or through one caller")
            elif cf.status == "mocked-only":
                out.append("    only reached through a mock: no test runs its real code")
        if path in loose:
            out.append(f"  <outside any function> changed {_ranges(loose[path])} - read it (constants, imports, "
                       f"configuration)")
    if rep.other_files:
        out.append("\nOther files changed (not mapped): " + ", ".join(rep.other_files))
    counts = {}
    for cf in rep.functions:
        counts[cf.status] = counts.get(cf.status, 0) + 1
    summary = ", ".join(f"{counts[s]} {s}" for s in ("direct", "indirect", "mocked-only", "untested") if s in counts)
    out.append(f"\n{len(rep.functions)} changed function(s): {summary or 'none'}")
    untested = [cf for cf in rep.functions if cf.status in ("untested", "mocked-only")]
    if untested:
        out.append("No real test reaches: " + ", ".join(f"{cf.file}:{cf.start} {cf.qualname}" for cf in untested))
    out.append("A test that reaches a function may still not check what changed: run mutate_diff.py and read the tests.")
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("root", nargs="?", default=".")
    src = ap.add_mutually_exclusive_group()
    src.add_argument("--diff", help="unified diff file whose changes are already applied to <root>")
    src.add_argument("--git", nargs="+", metavar="REV", help="arguments for `git diff` (e.g. main...HEAD); default HEAD")
    ap.add_argument("--json", metavar="FILE", help="also write the mapping as JSON")
    a = ap.parse_args(argv)
    root = os.path.abspath(a.root)
    try:
        changes, source = ds.load_diff(root, a.diff, a.git)
    except (OSError, RuntimeError) as e:
        print(f"map_tests: {e}", file=sys.stderr)
        return 2
    rep = build(root, changes, source)
    print(render(rep))
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(asdict(rep), f, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
