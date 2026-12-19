"""Eval sets: loading, validation and fixture materialisation.

An eval set is a JSON file:

    {
      "skill": "skills/hexagonal-check",          # skill under test (optional, path from the repository root)
      "description": "...",
      "prompt": "...",                            # default task prompt for every case (optional)
      "conditions": {...},                        # optional; default: baseline vs with-skill
      "out_of_scope": [ {matcher} ],              # reported findings that are neither right nor wrong
      "cases": [
        {
          "id": "kotlin-direction",
          "title": "Use case imports a persistence adapter",
          "split": "train",                       # or "holdout" (kept away from tune.py's proposer)
          "fixture": {"dir": "fixtures/kotlin-direction"}    # or {"files": {"path": "content", ...}}
          "prompt": "...",                        # overrides the set's prompt
          "expected": [ {"id": ..., "description": ..., matcher} ],
          "non_issues": [ {"id": ..., "description": ..., matcher} ],
          "neutral": [ {"description": ..., matcher} ],   # debatable findings: neither rewarded nor penalised
          "expected_verdict": ["NOT YET"]          # optional: any of these strings in the reported verdict
        }
      ]
    }

A matcher is {"file": "path/suffix" | "files": [...], "keywords": [["alt1", "alt2"], ["other"]]}:
the reported file must end with one of the files (whole path segments) and the reported text must contain
at least one alternative of every keyword group (case-insensitive). A matcher without files matches on
keywords alone.

A JSONL file (one case per line) is also accepted; set-level fields then come from command-line flags.
"""

from __future__ import annotations

import json
import os
import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_PROMPT = "Review this project and report the problems you find."


class EvalSetError(ValueError):
    pass


@dataclass
class Matcher:
    id: str
    description: str
    files: list[str] = field(default_factory=list)
    keywords: list[list[str]] = field(default_factory=list)
    severity: str = ""

    @staticmethod
    def parse(raw: dict, where: str, need_id: bool = True) -> "Matcher":
        if need_id and not raw.get("id"):
            raise EvalSetError(f"{where}: every expected finding and non-issue needs an 'id'")
        files = raw.get("files") or ([raw["file"]] if raw.get("file") else [])
        keywords = raw.get("keywords") or []
        if keywords and all(isinstance(k, str) for k in keywords):
            keywords = [keywords]  # a flat list is one group of alternatives
        for group in keywords:
            if not isinstance(group, list) or not group or not all(isinstance(k, str) for k in group):
                raise EvalSetError(f"{where}: 'keywords' must be a list of non-empty lists of strings")
        if not files and not keywords:
            raise EvalSetError(f"{where}: a matcher needs 'file(s)' or 'keywords'")
        return Matcher(id=raw.get("id", ""), description=raw.get("description", ""), files=list(files),
                       keywords=[[k.lower() for k in g] for g in keywords], severity=raw.get("severity", ""))


@dataclass
class Case:
    id: str
    title: str
    prompt: str
    fixture: dict
    expected: list[Matcher]
    non_issues: list[Matcher]
    expected_verdict: list[str] = field(default_factory=list)
    split: str = "train"
    neutral: list[Matcher] = field(default_factory=list)


@dataclass
class EvalSet:
    path: Path
    root: Path                     # repository root: paths in the set and in conditions resolve against it
    skill: str | None
    description: str
    cases: list[Case]
    conditions: dict[str, dict]
    out_of_scope: list[Matcher]

    def case(self, case_id: str) -> Case:
        for c in self.cases:
            if c.id == case_id:
                return c
        raise KeyError(case_id)

    def fixture_identifiers(self) -> set[str]:
        """Names a skill edit must not mention (overfitting guard): case ids and identifier-shaped fixture file
        stems — CamelCase (`TransferMoney`), snake_case (`crear_reserva`) or kebab-case (`book-room`). Plain
        words (`Wiring`, `Customer`, `main`) are left out: a general rule may well use them."""
        names: set[str] = {c.id for c in self.cases}
        for c in self.cases:
            for rel in fixture_files(self, c):
                stem = Path(rel).stem.split(".")[0]
                if len(stem) >= 6 and (re.search(r"[a-z][A-Z]", stem) or "_" in stem.strip("_") or "-" in stem):
                    names.add(stem)
        return names


def find_root(start: Path) -> Path:
    start = Path(start).resolve()  # a relative path has no parents beyond the working directory
    for p in [start, *start.parents]:
        if (p / ".claude-plugin").is_dir() or (p / ".git").exists():
            return p
    return Path.cwd()


def load(path: str | os.PathLike, skill: str | None = None, prompt: str | None = None) -> EvalSet:
    path = Path(path).resolve()
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".jsonl":
        raw = {"cases": [json.loads(line) for line in text.splitlines() if line.strip()]}
    else:
        raw = json.loads(text)
    root = find_root(path.parent)
    default_prompt = prompt or raw.get("prompt") or DEFAULT_PROMPT
    skill = skill or raw.get("skill")

    cases, seen = [], set()
    for i, rc in enumerate(raw.get("cases") or []):
        where = f"{path.name} case #{i + 1}"
        cid = rc.get("id")
        if not cid:
            raise EvalSetError(f"{where}: missing 'id'")
        if cid in seen:
            raise EvalSetError(f"{where}: duplicate id {cid!r}")
        seen.add(cid)
        fixture = rc.get("fixture") or {}
        if "dir" in fixture:
            fdir = (path.parent / fixture["dir"]).resolve()
            if not fdir.is_dir():
                raise EvalSetError(f"{where}: fixture dir not found: {fdir}")
            fixture = {"dir": str(fdir)}
        elif not isinstance(fixture.get("files"), dict):
            raise EvalSetError(f"{where}: 'fixture' needs 'dir' or a 'files' mapping")
        expected = [Matcher.parse(m, f"{where} expected") for m in rc.get("expected", [])]
        non_issues = [Matcher.parse(m, f"{where} non_issues") for m in rc.get("non_issues", [])]
        neutral = [Matcher.parse(m, f"{where} neutral", need_id=False) for m in rc.get("neutral", [])]
        ids = [m.id for m in expected + non_issues]
        if len(ids) != len(set(ids)):
            raise EvalSetError(f"{where}: expected/non_issue ids must be unique within a case")
        split = rc.get("split", "train")
        if split not in ("train", "holdout"):
            raise EvalSetError(f"{where}: split must be 'train' or 'holdout'")
        verdict = rc.get("expected_verdict") or []
        if isinstance(verdict, str):
            verdict = [verdict]
        cases.append(Case(id=cid, title=rc.get("title", cid), prompt=rc.get("prompt") or default_prompt,
                          fixture=fixture, expected=expected, non_issues=non_issues,
                          expected_verdict=verdict, split=split, neutral=neutral))
    if not cases:
        raise EvalSetError(f"{path.name}: no cases")

    conditions = raw.get("conditions") or {}
    if not conditions:
        conditions = {"baseline": {}}
        if skill:
            conditions["with-skill"] = {"skills": [skill]}
    out_of_scope = [Matcher.parse(m, f"{path.name} out_of_scope", need_id=False)
                    for m in raw.get("out_of_scope", [])]
    return EvalSet(path=path, root=root, skill=skill, description=raw.get("description", ""), cases=cases,
                   conditions=conditions, out_of_scope=out_of_scope)


def fixture_files(es: EvalSet, case: Case) -> list[str]:
    if "dir" in case.fixture:
        base = Path(case.fixture["dir"])
        return sorted(p.relative_to(base).as_posix() for p in base.rglob("*") if p.is_file())
    return sorted(case.fixture["files"])


def materialise(case: Case, dest: Path) -> None:
    """Write the case's fixture into an empty workspace directory."""
    dest.mkdir(parents=True, exist_ok=True)
    if "dir" in case.fixture:
        shutil.copytree(case.fixture["dir"], dest, dirs_exist_ok=True)
        return
    for rel, content in case.fixture["files"].items():
        target = (dest / rel).resolve()
        if dest.resolve() not in target.parents:
            raise EvalSetError(f"fixture path escapes the workspace: {rel}")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
