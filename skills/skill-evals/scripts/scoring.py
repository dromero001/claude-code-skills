"""Matching reported findings to ground truth, and the metrics built on it.

Each reported finding ends in exactly one outcome:

    tp             matches an expected finding not matched before          -> counts for recall and precision
    duplicate      matches an expected finding already matched             -> neutral (reported, not penalised)
    fp-trap        matches a known non-issue of the case                   -> false positive
    fp-unexpected  matches nothing in the ground truth                     -> false positive
    out-of-scope   matches a set-level out_of_scope or a case's neutral pattern -> neutral

and records who decided it: "rule" (file and keyword hints), "judge" (the optional LLM judge, for findings
the rules could not place) or "default" (no rule matched and no judge was asked).
"""

from __future__ import annotations

import math
import re
import statistics
from dataclasses import dataclass
from typing import Callable

from evalset import Case, Matcher

OUTCOMES = ("tp", "duplicate", "fp-trap", "fp-unexpected", "out-of-scope")


@dataclass
class Reported:
    file: str = ""
    line: int | None = None
    category: str = ""
    severity: str = ""
    summary: str = ""
    evidence: str = ""

    @property
    def text(self) -> str:
        return " ".join([self.category, self.summary, self.evidence]).lower()

    @staticmethod
    def from_dict(d: dict) -> "Reported":
        line = d.get("line")
        try:
            line = int(line) if line not in (None, "") else None
        except (TypeError, ValueError):
            line = None
        return Reported(file=str(d.get("file") or ""), line=line, category=str(d.get("category") or ""),
                        severity=str(d.get("severity") or ""), summary=str(d.get("summary") or ""),
                        evidence=str(d.get("evidence") or ""))


@dataclass
class Decision:
    index: int
    outcome: str
    decided_by: str
    ref: str = ""          # expected id, non-issue id or out-of-scope description
    reason: str = ""       # judge's reason, when the judge decided


@dataclass
class CaseScore:
    case_id: str
    expected_ids: list[str]
    found: list[str]
    decisions: list[Decision]
    verdict_ok: bool | None = None

    def count(self, outcome: str) -> int:
        return sum(1 for d in self.decisions if d.outcome == outcome)

    @property
    def tp(self) -> int:
        return len(self.found)

    @property
    def fp(self) -> int:
        return self.count("fp-trap") + self.count("fp-unexpected")

    @property
    def missed(self) -> list[str]:
        return [e for e in self.expected_ids if e not in self.found]


# A judge receives the case, the findings the rules could not place (index -> finding) and answers, for
# each index, {"expected_id": str|None, "non_issue_id": str|None, "reason": str}.
Judge = Callable[[Case, dict[int, Reported]], dict[int, dict]]


_LINE_SUFFIX = re.compile(r"(:\d+)+$")


def normalise_path(path: str, workspace: str | None = None) -> str:
    p = path.strip().strip("`'\"").replace("\\", "/")
    p = _LINE_SUFFIX.sub("", p)
    if workspace:
        ws = workspace.replace("\\", "/").rstrip("/") + "/"
        if p.lower().startswith(ws.lower()):
            p = p[len(ws):]
    while p.startswith("./"):
        p = p[2:]
    return p.strip("/").lower()


def same_file(reported: str, expected: str) -> bool:
    """True when one path is the other or a whole-segment suffix of it (`domain/Account.kt` matches
    `src/main/kotlin/com/bank/domain/Account.kt`, `Account.kt` too; `Count.kt` does not)."""
    r, e = normalise_path(reported), normalise_path(expected)
    if not r or not e:
        return False
    return r == e or r.endswith("/" + e) or e.endswith("/" + r)


def matches(m: Matcher, r: Reported) -> bool:
    if m.files and not any(same_file(r.file, f) for f in m.files):
        return False
    text = r.text
    return all(any(k in text for k in group) for group in m.keywords)


_VERDICT_PREFIX = re.compile(r"^\s*(\*\*)?\s*verdict\s*[:\-]\s*", re.I)


def verdict_label(verdict: str) -> str:
    v = _VERDICT_PREFIX.sub("", verdict or "")
    v = re.split(r"\(|—| - |:|\.|\n", v, maxsplit=1)[0]
    return " ".join(v.replace("*", "").split()).upper()


def verdict_matches(reported: str, expected: list[str]) -> bool | None:
    if not expected:
        return None
    label = verdict_label(reported)
    return any(label == " ".join(e.split()).upper() for e in expected)


def score_case(case: Case, reported: list[Reported], verdict: str = "", out_of_scope: list[Matcher] = (),
               judge: Judge | None = None) -> CaseScore:
    found: list[str] = []
    decisions: dict[int, Decision] = {}
    pending: dict[int, Reported] = {}

    def place_expected(i: int, eid: str, by: str, reason: str = "") -> None:
        if eid in found:
            decisions[i] = Decision(i, "duplicate", by, eid, reason)
        else:
            found.append(eid)
            decisions[i] = Decision(i, "tp", by, eid, reason)

    for i, r in enumerate(reported):
        hits = [m for m in case.expected if matches(m, r)]
        if hits:
            fresh = [m for m in hits if m.id not in found]
            place_expected(i, (fresh or hits)[0].id, "rule")
            continue
        trap = next((m for m in case.non_issues if matches(m, r)), None)
        if trap:
            decisions[i] = Decision(i, "fp-trap", "rule", trap.id)
            continue
        oos = next((m for m in [*out_of_scope, *case.neutral] if matches(m, r)), None)
        if oos:
            decisions[i] = Decision(i, "out-of-scope", "rule", oos.description or "out of scope")
            continue
        pending[i] = r

    answers = judge(case, pending) if (judge and pending) else {}
    expected_ids = {m.id for m in case.expected}
    trap_ids = {m.id for m in case.non_issues}
    for i in pending:
        a = answers.get(i) or {}
        eid, nid, reason = a.get("expected_id"), a.get("non_issue_id"), a.get("reason", "")
        if eid in expected_ids:
            place_expected(i, eid, "judge", reason)
        elif nid in trap_ids:
            decisions[i] = Decision(i, "fp-trap", "judge", nid, reason)
        elif i in answers:
            decisions[i] = Decision(i, "fp-unexpected", "judge", "", reason)
        else:
            decisions[i] = Decision(i, "fp-unexpected", "default")

    return CaseScore(case_id=case.id, expected_ids=[m.id for m in case.expected], found=found,
                     decisions=[decisions[i] for i in sorted(decisions)],
                     verdict_ok=verdict_matches(verdict, case.expected_verdict))


def ratio(num: float, den: float) -> float | None:
    return num / den if den else None


def f1(p: float | None, r: float | None) -> float | None:
    if p is None or r is None:
        return None
    return 0.0 if p + r == 0 else 2 * p * r / (p + r)


def micro(scores: list[CaseScore]) -> dict:
    """Micro-averaged metrics over the cases of one run of one condition."""
    tp = sum(s.tp for s in scores)
    fp = sum(s.fp for s in scores)
    expected = sum(len(s.expected_ids) for s in scores)
    verdicts = [s.verdict_ok for s in scores if s.verdict_ok is not None]
    precision = ratio(tp, tp + fp)
    if precision is None and expected == 0:
        precision = 1.0  # nothing to find and nothing reported: perfectly precise
    recall = ratio(tp, expected)
    return {
        "tp": tp, "fp": fp, "expected": expected,
        "duplicates": sum(s.count("duplicate") for s in scores),
        "out_of_scope": sum(s.count("out-of-scope") for s in scores),
        "precision": precision, "recall": recall, "f1": f1(precision, recall),
        "fp_per_case": fp / len(scores) if scores else None,
        "fp_trap": sum(s.count("fp-trap") for s in scores),
        "traps_per_case": sum(s.count("fp-trap") for s in scores) / len(scores) if scores else None,
        "verdict_accuracy": ratio(sum(verdicts), len(verdicts)),
    }


def spread(values: list[float | None]) -> dict:
    """Mean, sample standard deviation, min and max of the defined values."""
    xs = [v for v in values if v is not None and not (isinstance(v, float) and math.isnan(v))]
    if not xs:
        return {"n": 0, "mean": None, "sd": None, "min": None, "max": None}
    return {"n": len(xs), "mean": statistics.fmean(xs), "sd": statistics.stdev(xs) if len(xs) > 1 else 0.0,
            "min": min(xs), "max": max(xs)}


def hit_rates(scores_by_run: list[list[CaseScore]]) -> dict[str, dict[str, float]]:
    """case id -> expected id -> fraction of runs that found it."""
    out: dict[str, dict[str, list[int]]] = {}
    for run in scores_by_run:
        for s in run:
            per = out.setdefault(s.case_id, {e: [] for e in s.expected_ids})
            for e in s.expected_ids:
                per.setdefault(e, []).append(1 if e in s.found else 0)
    return {c: {e: (sum(v) / len(v) if v else 0.0) for e, v in per.items()} for c, per in out.items()}
