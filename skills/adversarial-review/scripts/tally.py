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

A vote may also say ACCEPTED (the fact is true, but the specification, an ADR or the change's own documents accept
it) and may carry "narrowed": how the claim really holds when it is narrower than written. A claim may carry
"latent": true when step 3 found no trigger reachable today.

Rules (the same ones SKILL.md states, applied mechanically):
- A REFUTED or ACCEPTED vote without evidence counts as INCONCLUSIVE: it needs a guard, a document or an output.
- `reproduced: true` counts only with evidence and only from the reproduce angle (guard and premise do not run it).
- REFUTED by a strict majority of the votes                        -> REFUTED.
- An ACCEPTED vote and a strict majority of STANDS + ACCEPTED      -> ACCEPTED (true but allowed; reported apart).
- Every vote STANDS and the reproduce angle reproduced it          -> CONFIRMED, confidence HIGH.
- A strict majority STANDS                                         -> CONFIRMED, confidence MEDIUM.
- Anything else (split, inconclusive, no votes)                    -> UNVERIFIED, confidence LOW (reported, not hidden).
- A STANDS vote with "narrowed" caps the confidence at MEDIUM; a confirmed claim labelled latent becomes LATENT.
Verdict: CHANGES REQUIRED when a CONFIRMED claim has severity high or medium; otherwise APPROVED. ACCEPTED, LATENT
and UNVERIFIED claims are reported and never block.
Python 3.9+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import sys

VERDICTS = ("REFUTED", "STANDS", "ACCEPTED", "INCONCLUSIVE")
SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2}
NON_RUNNING_ANGLES = ("guard", "premise")


def normalise_vote(vote: dict) -> dict:
    verdict = str(vote.get("verdict", "")).strip().upper().replace(" ", "_")
    verdict = {"NOT_REFUTED": "STANDS", "CONFIRMED": "STANDS", "UPHELD": "STANDS",
               "TRUE_BUT_ACCEPTED": "ACCEPTED"}.get(verdict, verdict)
    if verdict not in VERDICTS:
        verdict = "INCONCLUSIVE"
    evidence = [e for e in (vote.get("evidence") or []) if str(e).strip()]
    note = ""
    if verdict in ("REFUTED", "ACCEPTED") and not evidence:
        note = ("refutation" if verdict == "REFUTED" else "acceptance") + " without evidence ignored"
        verdict = "INCONCLUSIVE"
    refuter = str(vote.get("refuter", ""))
    reproduced = bool(vote.get("reproduced")) and bool(evidence) and refuter.lower() not in NON_RUNNING_ANGLES
    narrowed = str(vote.get("narrowed") or "").strip() if verdict == "STANDS" else ""
    return {"refuter": refuter, "verdict": verdict, "evidence": evidence, "reproduced": reproduced,
            "reason": vote.get("reason", ""), "narrowed": narrowed, "note": note}


def decide(claim: dict) -> dict:
    votes = [normalise_vote(v) for v in claim.get("votes") or []]
    n = len(votes)
    refuted = sum(v["verdict"] == "REFUTED" for v in votes)
    stands = sum(v["verdict"] == "STANDS" for v in votes)
    accepted = sum(v["verdict"] == "ACCEPTED" for v in votes)
    narrowed = next((v["narrowed"] for v in votes if v["narrowed"]), "")
    if n and refuted * 2 > n:
        status, confidence = "REFUTED", None
    elif accepted and (stands + accepted) * 2 > n:
        status, confidence = "ACCEPTED", None
    elif n and stands == n and any(v["reproduced"] for v in votes) and not narrowed:
        status, confidence = "CONFIRMED", "HIGH"
    elif n and stands * 2 > n:
        status, confidence = "CONFIRMED", "MEDIUM"
    else:
        status, confidence = "UNVERIFIED", "LOW"
    if status == "CONFIRMED" and claim.get("latent"):
        status = "LATENT"
    inconclusive = n - stands - refuted - accepted
    counts = f"{stands} stand · {refuted} refuted · " + (f"{accepted} accepted · " if accepted else "") + \
        f"{inconclusive} inconclusive"
    return {**{k: v for k, v in claim.items() if k != "votes"}, "votes": votes, "status": status,
            "confidence": confidence, "narrowed": narrowed, "tally": counts}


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
                       "unverified": count("UNVERIFIED"), "accepted": count("ACCEPTED"), "latent": count("LATENT")},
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
        if c.get("narrowed"):
            lines += [f"- Holds only: {c['narrowed']}"]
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
    accepted = [c for c in result["claims"] if c["status"] == "ACCEPTED"]
    if accepted:
        lines += ["## True but accepted (the specification, an ADR or the change's documents allow it)", ""]
        lines += [f"- {c.get('id', '')} [{c.get('severity', '?')}] `{_loc(c)}` — {c.get('claim', '')}"
                  + (f" ({_best_evidence(c, 'ACCEPTED')})" if _best_evidence(c, "ACCEPTED") else "")
                  for c in accepted]
        lines.append("")
    latent = [c for c in result["claims"] if c["status"] == "LATENT"]
    if latent:
        lines += ["## Latent (the mechanism is real, but no trigger reaches it today)", ""]
        lines += [f"- {c.get('id', '')} [{c.get('severity', '?')}] `{_loc(c)}` — {c.get('claim', '')} ({c['tally']})"
                  for c in latent]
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
    # Read stdin as UTF-8 bytes: the console code page (cp1252 on many Windows machines) would garble the evidence.
    stdin = getattr(sys.stdin, "buffer", None)
    if args.votes != "-":
        text = open(args.votes, encoding="utf-8-sig").read()
    else:
        text = stdin.read().decode("utf-8-sig") if stdin is not None else sys.stdin.read()
    result = tally(json.loads(text))
    print(json.dumps(result, indent=1, ensure_ascii=False) if args.json else markdown(result), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
