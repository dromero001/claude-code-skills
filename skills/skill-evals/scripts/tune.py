#!/usr/bin/env python3
"""Propose one edit to a SKILL.md from its eval errors, measure it, and keep it only if it wins.

    python tune.py EVALSET.json [--skill DIR] [--before DIR/results.json] [--repeats 2] [--out DIR] [--apply]

1. Before: the skill's numbers (from --before, or measured now).
2. Errors: misses and false positives on the *train* cases only; holdout cases are never shown to the
   proposer, so they tell whether an edit generalises or only fits the cases it saw.
3. Proposal: an agent rewrites SKILL.md (smallest change that addresses the pattern behind the errors).
   Mechanical guards reject it before any run: frontmatter name changed, file grown by more than 40%,
   or names of fixture files/classes appearing in the text (overfitting to the eval set).
4. After: the same cases, repeats and model on a temporary copy of the skill with the edit.
5. Decision: kept only if train F1 gains at least --min-gain *and* more than the run-to-run spread, recall
   and precision do not drop, no expected finding that was found at least half of the time is now never
   found, no case gains a false positive on average, and holdout F1 does not drop.

Writes the proposed SKILL.md, the unified diff, both results and a tune.md with the numbers and the
decision. The real SKILL.md is only touched with --apply, and only when the edit was accepted.
"""

from __future__ import annotations

import argparse
import datetime as dt
import difflib
import json
import re
import shutil
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import agent  # noqa: E402
import evalset  # noqa: E402
import report  # noqa: E402
import run_evals  # noqa: E402


@dataclass
class Decision:
    accepted: bool
    gain: float | None
    reasons: list[str] = field(default_factory=list)


def _mean(summary: dict, metric: str):
    return summary["metrics"][metric]["mean"]


def decide(before: dict, after: dict, *, before_case_fp: dict, after_case_fp: dict,
           holdout_before: dict | None = None, holdout_after: dict | None = None,
           min_gain: float = 0.03, tolerance: float = 0.0) -> Decision:
    """Accept only a real, regression-free improvement. `before`/`after` are condition summaries of the
    train cases (run_evals.summarise), `*_case_fp` the mean false positives per case."""
    reasons: list[str] = []
    fb, fa = _mean(before, "f1"), _mean(after, "f1")
    if fb is None or fa is None:
        return Decision(False, None, ["F1 is undefined (no expected findings or no successful runs)"])
    gain = fa - fb
    noise = max(before["metrics"]["f1"]["sd"] or 0.0, after["metrics"]["f1"]["sd"] or 0.0)
    needed = max(min_gain, noise)
    if gain < needed:
        reasons.append(f"F1 gain {gain:+.3f} is below the bar {needed:.3f} (min gain {min_gain:.3f}, "
                       f"run-to-run spread {noise:.3f})")
    for metric in ("recall", "precision"):
        b, a = _mean(before, metric), _mean(after, metric)
        if b is not None and a is not None and a < b - tolerance:
            reasons.append(f"{metric} dropped {b:.3f} -> {a:.3f}")
    for case_id, rates in before["hit_rates"].items():
        for eid, rate in rates.items():
            now = after["hit_rates"].get(case_id, {}).get(eid, 0.0)
            if rate >= 0.5 and now == 0.0:
                reasons.append(f"regression: {case_id}/{eid} was found in {rate:.0%} of runs, now never")
    for case_id, fp in after_case_fp.items():
        was = before_case_fp.get(case_id, 0.0)
        if fp >= was + 1:
            reasons.append(f"regression: {case_id} false positives {was:g} -> {fp:g} per run")
    if holdout_before and holdout_after:
        hb, ha = _mean(holdout_before, "f1"), _mean(holdout_after, "f1")
        if hb is not None and ha is not None and ha < hb - tolerance:
            reasons.append(f"holdout F1 dropped {hb:.3f} -> {ha:.3f} (the edit does not generalise)")
    return Decision(accepted=not reasons, gain=gain, reasons=reasons)


def guard_candidate(original: str, candidate: str, identifiers: set[str], max_growth: float = 0.4) -> list[str]:
    """Mechanical reasons to reject a proposal without spending a run on it."""
    problems = []
    name_of = lambda t: (agent.parse_frontmatter(t)[0].get("name") or "")  # noqa: E731
    if not candidate.startswith("---") or name_of(candidate) != name_of(original):
        problems.append("the frontmatter or the skill name changed")
    if len(candidate) > len(original) * (1 + max_growth):
        problems.append(f"the file grew by more than {max_growth:.0%}")
    leaked = sorted(i for i in identifiers
                    if re.search(rf"\b{re.escape(i)}\b", candidate) and not re.search(rf"\b{re.escape(i)}\b", original))
    if leaked:
        problems.append("it names fixture files or classes from the eval set: " + ", ".join(leaked[:8]))
    return problems


def collect_errors(results: dict, es: evalset.EvalSet, condition: str) -> dict:
    """Misses and false positives of the train cases, worded for the proposer (no ids, no file paths)."""
    misses, fps = [], []
    for case_id, rates in results["summary"][condition]["hit_rates"].items():
        case = es.case(case_id)
        if case.split != "train":
            continue
        for eid, rate in rates.items():
            if rate < 1:
                m = next(x for x in case.expected if x.id == eid)
                misses.append({"situation": case.title, "missed_problem": m.description,
                               "found_in_share_of_runs": round(rate, 2)})
    for run in results["runs"]:
        if run["condition"] != condition or not run.get("score") or es.case(run["case"]).split != "train":
            continue
        case = es.case(run["case"])
        for d in run["score"]["decisions"]:
            if not d["outcome"].startswith("fp"):
                continue
            f = run["output"]["findings"][d["index"]]
            why = next((m.description for m in case.non_issues if m.id == d["ref"]), "") if d["outcome"] == "fp-trap" \
                else "not a problem according to the reviewed ground truth"
            fps.append({"situation": case.title, "reported": f.get("summary", ""), "why_wrong": why})
    return {"misses": misses, "false_positives": fps}


PROPOSER_SCHEMA = {"type": "object",
                   "properties": {"skill_md": {"type": "string"}, "rationale": {"type": "string"}},
                   "required": ["skill_md", "rationale"]}


def proposer_prompt(skill_md: str, errors: dict) -> str:
    return (
        "You maintain the instructions of a Claude Code skill. Agents that followed the SKILL.md below were "
        "measured on a set of review tasks; these are the errors they made (misses: real problems they did "
        "not report; false positives: things they reported that were not problems).\n\n"
        f"ERRORS:\n{json.dumps(errors, indent=1)}\n\nSKILL.md:\n<skill>\n{skill_md}\n</skill>\n\n"
        "Propose ONE revision of SKILL.md that addresses the pattern behind these errors.\n"
        "- Make the smallest change that would plausibly fix the pattern; keep the structure, tone and "
        "frontmatter (the `name` must not change).\n"
        "- Write general rules that would hold for any project. Never mention the situations, files, "
        "classes or projects of the errors: the edit is tested on cases you have not seen.\n"
        "- Do not add length for its own sake; removing a misleading sentence is a valid edit.\n"
        "Return the complete revised file in `skill_md` and two or three sentences in `rationale`."
    )


def case_fp_means(results: dict, condition: str) -> dict[str, float]:
    per: dict[str, list[int]] = {}
    for r in results["runs"]:
        if r["condition"] == condition and r.get("score"):
            per.setdefault(r["case"], []).append(
                sum(1 for d in r["score"]["decisions"] if d["outcome"].startswith("fp")))
    return {c: sum(v) / len(v) for c, v in per.items()}


def split_summary(results: dict, es: evalset.EvalSet, condition: str, split: str) -> dict | None:
    runs = [r for r in results["runs"] if r["condition"] == condition and es.case(r["case"]).split == split]
    if not runs:
        return None
    return run_evals.summarise(es, runs, [condition])[condition]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("evalset")
    ap.add_argument("--skill", help="skill folder to tune (default: the eval set's 'skill')")
    ap.add_argument("--condition", default="with-skill", help="condition whose skill is tuned")
    ap.add_argument("--before", help="results.json of a run with the current skill (else measured now)")
    ap.add_argument("--repeats", type=int, default=1)
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--proposer-model", default="opus")
    ap.add_argument("--min-gain", type=float, default=0.03)
    ap.add_argument("--parallel", type=int, default=2)
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--max-budget-usd", type=float, default=3.0)
    ap.add_argument("--candidate", help="use this SKILL.md as the proposal instead of asking an agent")
    ap.add_argument("--rationale", default="(given with --candidate)", help="the candidate's rationale, for tune.md")
    ap.add_argument("--out", help="output folder (default ./eval-results/tune-<time>)")
    ap.add_argument("--apply", action="store_true", help="write an ACCEPTED edit into the real SKILL.md")
    args = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):  # tables use ± and –; Windows consoles default to cp1252
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    log = lambda m: print(m, file=sys.stderr, flush=True)  # noqa: E731

    es = evalset.load(args.evalset, skill=args.skill)
    skill_dir = (Path(args.skill) if args.skill else es.root / es.skill).resolve()
    if args.condition not in es.conditions:
        es.conditions[args.condition] = {"skills": [str(skill_dir)]}
    out = Path(args.out or Path("eval-results") / f"tune-{dt.datetime.now():%Y%m%d-%H%M}")
    out.mkdir(parents=True, exist_ok=True)
    original = (skill_dir / "SKILL.md").read_text(encoding="utf-8")

    common = dict(timeout_s=args.timeout, max_budget_usd=args.max_budget_usd, parallel=args.parallel, log=log)
    if args.before:
        before = json.loads(Path(args.before).read_text(encoding="utf-8"))
    else:
        log("measuring the current skill ...")
        before = run_evals.evaluate(es, [args.condition], args.repeats, args.model, skill_override=skill_dir, **common)
    run_evals.write_outputs(out / "before", before, es)

    proposer_cost = None
    if args.candidate:
        candidate, rationale = Path(args.candidate).read_text(encoding="utf-8"), args.rationale
    else:
        errors = collect_errors(before, es, args.condition)
        if not errors["misses"] and not errors["false_positives"]:
            print("no train errors to learn from; nothing to tune")
            return 0
        log(f"asking {args.proposer_model} for an edit ({len(errors['misses'])} misses, "
            f"{len(errors['false_positives'])} false positives) ...")
        answer, usage = agent.ask_json(proposer_prompt(original, errors), PROPOSER_SCHEMA, args.proposer_model,
                                       Path(tempfile.gettempdir()), timeout_s=600)
        proposer_cost = usage.get("cost_usd")
        if not answer:
            print("the proposer returned no usable answer")
            return 1
        candidate, rationale = answer["skill_md"], answer["rationale"]
    if not candidate.endswith("\n"):
        candidate += "\n"
    (out / "SKILL.proposed.md").write_text(candidate, encoding="utf-8")
    diff = "".join(difflib.unified_diff(original.splitlines(True), candidate.splitlines(True),
                                        "SKILL.md (current)", "SKILL.md (proposed)"))
    (out / "skill.diff").write_text(diff, encoding="utf-8")

    problems = guard_candidate(original, candidate, es.fixture_identifiers())
    if problems:
        decision, after = Decision(False, None, ["rejected before running: " + p for p in problems]), None
    else:
        tmp = Path(tempfile.mkdtemp(prefix="skill-tune-")) / skill_dir.name
        shutil.copytree(skill_dir, tmp, ignore=shutil.ignore_patterns("__pycache__"))
        (tmp / "SKILL.md").write_text(candidate, encoding="utf-8")
        log("measuring the proposed skill ...")
        after = run_evals.evaluate(es, [args.condition], int(before["repeats"]), before["model"],
                                   skill_override=tmp, cases=before["cases"], **common)
        run_evals.write_outputs(out / "after", after, es)
        shutil.rmtree(tmp.parent, ignore_errors=True)
        c = args.condition
        decision = decide(split_summary(before, es, c, "train"), split_summary(after, es, c, "train"),
                          before_case_fp=case_fp_means(before, c), after_case_fp=case_fp_means(after, c),
                          holdout_before=split_summary(before, es, c, "holdout"),
                          holdout_after=split_summary(after, es, c, "holdout"), min_gain=args.min_gain)

    lines = [f"# Tune — `{skill_dir.name}`", "", f"Proposer: `{args.proposer_model}` · agent: `{before['model']}` · "
             f"repeats: {before['repeats']}" + (f" · proposal cost: ${proposer_cost:.2f}" if proposer_cost else ""), "", f"**Decision: {'ACCEPTED' if decision.accepted else 'REJECTED'}**"
             + (f" (train F1 gain {decision.gain:+.3f})" if decision.gain is not None else ""), ""]
    lines += [f"- {r}" for r in decision.reasons] + ["", "## Rationale", "", rationale, ""]
    if after:
        both = {"summary": {"before": before["summary"][args.condition], "after": after["summary"][args.condition]}}
        lines += ["## Numbers (all cases)", "", report.summary_table(both), ""]
    lines += ["## Diff", "", "```diff", diff.rstrip(), "```", ""]
    (out / "tune.md").write_text("\n".join(lines), encoding="utf-8")

    if decision.accepted and args.apply:
        (skill_dir / "SKILL.md").write_text(candidate, encoding="utf-8")
        log(f"applied to {skill_dir / 'SKILL.md'}")
    print(("ACCEPTED" if decision.accepted else "REJECTED") + "".join(f"\n- {r}" for r in decision.reasons))
    print(f"written: {out / 'tune.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
