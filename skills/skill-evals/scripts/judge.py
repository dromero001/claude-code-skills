"""Optional LLM judge for the findings the deterministic rules could not place.

The judge only sees findings that matched no expected finding, no known non-issue and no out-of-scope
pattern by file and keywords. It answers with a written rubric, and every decision it makes is recorded as
`decided_by: judge` with its reason, so a reader can audit it.
"""

from __future__ import annotations

import json
from pathlib import Path

from agent import ask_json
from evalset import Case
from scoring import Judge, Reported

RUBRIC = """\
You are grading the output of a code-review agent against a ground truth. For each REPORTED finding,
decide which single ground-truth item it corresponds to, if any.

Rubric:
1. EXPECTED match: the reported finding identifies the same underlying problem as an expected finding,
   at the same place (the same file, class or dependency), even if worded differently or more generally.
   A different problem in the same file is NOT a match. Naming the right file for the wrong reason is
   NOT a match.
2. NON-ISSUE match: the reported finding flags, as a problem, what a non-issue describes as acceptable
   (for example a trade-off the project recorded on purpose).
3. NONE: anything else, including real-looking problems that are not in the ground truth.
4. When you are unsure between a match and NONE, answer NONE. The ground truth is the reference;
   do not reward vague findings.
5. Give a one-sentence reason quoting the words of the finding that decided it.
"""

SCHEMA = {
    "type": "object",
    "properties": {
        "decisions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "index": {"type": "integer"},
                    "expected_id": {"type": ["string", "null"]},
                    "non_issue_id": {"type": ["string", "null"]},
                    "reason": {"type": "string"},
                },
                "required": ["index", "reason"],
            },
        }
    },
    "required": ["decisions"],
}


def build_prompt(case: Case, pending: dict[int, Reported]) -> str:
    truth = {
        "expected": [{"id": m.id, "description": m.description, "files": m.files} for m in case.expected],
        "non_issues": [{"id": m.id, "description": m.description, "files": m.files} for m in case.non_issues],
    }
    reported = [{"index": i, "file": r.file, "line": r.line, "category": r.category, "summary": r.summary,
                 "evidence": r.evidence[:600]} for i, r in pending.items()]
    return (f"{RUBRIC}\nCase: {case.title}\n\nGROUND TRUTH:\n{json.dumps(truth, indent=1)}\n\n"
            f"REPORTED (unplaced) findings:\n{json.dumps(reported, indent=1)}\n\n"
            "Answer with one decision per reported index.")


def parse_answer(answer: dict | None, pending: dict[int, Reported]) -> dict[int, dict]:
    out = {}
    for d in (answer or {}).get("decisions", []):
        i = d.get("index")
        if i in pending:
            out[i] = {"expected_id": d.get("expected_id"), "non_issue_id": d.get("non_issue_id"),
                      "reason": d.get("reason", "")}
    return out


def make_judge(model: str, cwd: Path, ledger: list | None = None) -> Judge:
    def judge(case: Case, pending: dict[int, Reported]) -> dict[int, dict]:
        answer, usage = ask_json(build_prompt(case, pending), SCHEMA, model, cwd)
        if ledger is not None:
            ledger.append({"case": case.id, **usage})
        return parse_answer(answer, pending)
    return judge
