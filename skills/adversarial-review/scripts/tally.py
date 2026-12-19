#!/usr/bin/env python3
"""Count the refuters' votes on each claim and write the adversarial-review report.

    python tally.py votes.json            # Markdown report
    python tally.py votes.json --json     # the same decisions as JSON
    python tally.py - < votes.json        # read from stdin

Input:
    {"change": "what was reviewed", "reviewers": ["code-reviewer", "risk-reviewer"], "raw_findings": 9,
     "claims": [{"id": "F1", "file": "shop/orders.py", "line": 63, "severity": "high",
                 "claim": "page 1 returns the second page: offset = page * size with 1-based pages",
                 "raised_by": ["code-reviewer"],
                 "votes": [{"refuter": "guard", "verdict": "STANDS", "reproduced": true,
                            "evidence": ["python -c ... -> ids [21..40] for page=1"], "reason": "..."}]}],
     "judgement_calls": [{"file": "...", "claim": "...", "raised_by": ["code-reviewer"]}]}

Rules (the same ones SKILL.md states, applied mechanically):
- A REFUTED vote without evidence counts as INCONCLUSIVE: disproving needs a guard, a test or an output.
- `reproduced: true` without evidence counts as not reproduced.
- REFUTED by a strict majority of the votes          -> REFUTED.
- Every vote STANDS and at least one reproduced it    -> CONFIRMED, confidence HIGH.
- A strict majority STANDS                            -> CONFIRMED, confidence MEDIUM.
- Anything else (split, inconclusive, no votes)       -> UNVERIFIED, confidence LOW (reported, not hidden).
Verdict: CHANGES REQUIRED when a confirmed claim has severity high or medium; otherwise APPROVED.
Python 3.9+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import sys

VERDICTS = ("REFUTED", "STANDS", "INCONCLUSIVE")
SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2}


def normalise_vote(vote: dict) -> dict:
    verdict = str(vote.get("verdict", "")).strip().upper().replace(" ", "_")
    verdict = {"NOT_REFUTED": "STANDS", "CONFIRMED": "STANDS", "UPHELD": "STANDS"}.get(verdict, verdict)
    if verdict not in VERDICTS:
        verdict = "INCONCLUSIVE"
    evidence = [e for e in (vote.get("evidence") or []) if str(e).strip()]
    note = ""
    if verdict == "REFUTED" and not evidence:
        verdict, note = "INCONCLUSIVE", "refutation without evidence ignored"
    return {"refuter": vote.get("refuter", ""), "verdict": verdict, "evidence": evidence,
            "reproduced": bool(vote.get("reproduced")) and bool(evidence), "reason": vote.get("reason", ""),
            "note": note}


def decide(claim: dict) -> dict:
    votes = [normalise_vote(v) for v in claim.get("votes") or []]
    n = len(votes)
    refuted = sum(v["verdict"] == "REFUTED" for v in votes)
    stands = sum(v["verdict"] == "STANDS" for v in votes)
    if n and refuted * 2 > n:
        status, confidence = "REFUTED", None
    elif n and stands == n and any(v["reproduced"] for v in votes):
        status, confidence = "CONFIRMED", "HIGH"
    elif n and stands * 2 > n:
        status, confidence = "CONFIRMED", "MEDIUM"
    else:
        status, confidence = "UNVERIFIED", "LOW"
    return {**{k: v for k, v in claim.items() if k != "votes"}, "votes": votes, "status": status,
            "confidence": confidence, "tally": f"{stands} stand · {refuted} refuted · {n - stands - refuted} inconclusive"}


def tally(doc: dict) -> dict:
    claims = sorted((decide(c) for c in doc.get("claims") or []),
                    key=lambda c: (SEVERITY_ORDER.get(str(c.get("severity", "")).lower(), 3), str(c.get("id", ""))))
    blocking = [c for c in claims if c["status"] == "CONFIRMED"
                and str(c.get("severity", "")).lower() in ("high", "medium")]
    count = lambda s: sum(c["status"] == s for c in claims)  # noqa: E731
    return {"change": doc.get("change", ""), "reviewers": doc.get("reviewers", []),
            "raw_findings": doc.get("raw_findings"), "claims": claims,
            "judgement_calls": doc.get("judgement_calls", []),
            "counts": {"claims": len(claims), "confirmed": count("CONFIRMED"), "refuted": count("REFUTED"),
                       "unverified": count("UNVERIFIED")},
            "verdict": "CHANGES REQUIRED" if blocking else "APPROVED"}


def _loc(c: dict) -> str:
    loc = c.get("file") or "(change-wide)"
    return f"{loc}:{c['line']}" if c.get("line") else loc


def _best_evidence(c: dict, verdict: str) -> str:
    for v in c["votes"]:
        if v["verdict"] == verdict and v["evidence"]:
            return "; ".join(str(e) for e in v["evidence"][:2])
    return ""


def markdown(result: dict) -> str:
    k = result["counts"]
    raw = f"{result['raw_findings']} raw findings → " if result.get("raw_findings") is not None else ""
    lines = [f"# Adversarial review — {result['change'] or 'change'}", "",
             f"Reviewers: {', '.join(result['reviewers']) or 'n/a'} · {raw}{k['claims']} claims → "
             f"**{k['confirmed']} confirmed**, {k['refuted']} refuted, {k['unverified']} unverified", ""]
    confirmed = [c for c in result["claims"] if c["status"] == "CONFIRMED"]
    lines += ["## Confirmed", ""]
    if not confirmed:
        lines += ["None.", ""]
    for c in confirmed:
        lines += [f"### {c.get('id', '')} [{c.get('severity', '?')}] `{_loc(c)}` — confidence {c['confidence']}", "",
                  c.get("claim", ""), ""]
        if c.get("trigger"):
            lines += [f"- Trigger: {c['trigger']}"]
        lines += [f"- Votes: {c['tally']}" + (" (reproduced)" if any(v["reproduced"] for v in c["votes"]) else ""),
                  f"- Evidence: {_best_evidence(c, 'STANDS') or 'see votes'}",
                  f"- Raised by: {', '.join(c.get('raised_by', [])) or 'n/a'}"]
        if c.get("fix"):
            lines.append(f"- Fix: {c['fix']}")
        lines.append("")
    unverified = [c for c in result["claims"] if c["status"] == "UNVERIFIED"]
    if unverified:
        lines += ["## Unverified (split or inconclusive — check by hand)", ""]
        lines += [f"- {c.get('id', '')} [{c.get('severity', '?')}] `{_loc(c)}` — {c.get('claim', '')} ({c['tally']})"
                  for c in unverified]
        lines.append("")
    refuted = [c for c in result["claims"] if c["status"] == "REFUTED"]
    lines += ["## Refuted", ""]
    if not refuted:
        lines += ["None.", ""]
    else:
        lines += ["| Claim | Raised by | Why it does not hold | Votes |", "|---|---|---|---|"]
        for c in refuted:
            why = next((v["reason"] for v in c["votes"] if v["verdict"] == "REFUTED" and v["reason"]), "")
            ev = _best_evidence(c, "REFUTED")
            cell = (why + (f" ({ev})" if ev else "")).replace("|", "\\|").replace("\n", " ")
            lines.append(f"| {c.get('id', '')} `{_loc(c)}`: {c.get('claim', '')} | {', '.join(c.get('raised_by', []))} "
                         f"| {cell} | {c['tally']} |")
        lines.append("")
    ignored = [(c, v) for c in result["claims"] for v in c["votes"] if v["note"]]
    if ignored:
        lines += ["Votes not counted: " + "; ".join(f"{c.get('id', '')} ({v['refuter'] or 'refuter'}): {v['note']}"
                                                   for c, v in ignored), ""]
    if result["judgement_calls"]:
        lines += ["## Judgement calls (not refutable, not blocking)", ""]
        lines += [f"- `{j.get('file', '')}` — {j.get('claim', '')}" for j in result["judgement_calls"][:3]]
        lines.append("")
    lines += [f"Verdict: {result['verdict']}"]
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("votes", help="votes JSON file, or - for stdin")
    ap.add_argument("--json", action="store_true", help="print the decisions as JSON instead of Markdown")
    args = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    text = sys.stdin.read() if args.votes == "-" else open(args.votes, encoding="utf-8").read()
    result = tally(json.loads(text))
    print(json.dumps(result, indent=1, ensure_ascii=False) if args.json else markdown(result), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
