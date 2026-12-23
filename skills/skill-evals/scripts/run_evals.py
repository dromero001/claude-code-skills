#!/usr/bin/env python3
"""Run an eval set against Claude Code headless, with and without a skill, and score the results.

    python run_evals.py EVALSET.json [--repeats 2] [--model sonnet] [--judge sonnet] [--out DIR]
    python run_evals.py EVALSET.json --dry-run                 # print the commands, run nothing
    python run_evals.py --rescore DIR/results.json [--judge M]  # score recorded outputs again, no agent runs
    python run_evals.py --retry-failed DIR/results.json         # run again only the runs that failed

Writes DIR/results.json (every raw output, every match decision, the summary), DIR/report.md and
DIR/chart.svg. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import shutil
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import agent  # noqa: E402
import evalset  # noqa: E402
import report  # noqa: E402
import scoring  # noqa: E402

METRICS = ("recall", "precision", "f1", "fp_per_case", "traps_per_case", "verdict_accuracy")
WORKSPACE = "<workspace>"


def machine_paths(workspace: Path, root: Path) -> dict[str, str]:
    """Most specific first: the run's workspace, its temporary folder, the temp root, the repository, home."""
    return {str(workspace): WORKSPACE, str(workspace.parent): "<tmp>/run", tempfile.gettempdir(): "<tmp>",
            str(root): "<repo>", str(Path.home()): "~"}


def scrub(data: dict, replacements: dict[str, str]) -> dict:
    """Replace machine-specific paths (the temporary workspace, the repository) in a recorded output, in
    both slash styles, so results can be published and re-scored anywhere."""
    text = json.dumps(data)
    for path, token in replacements.items():
        fwd = path.replace("\\", "/")
        variants = {path, fwd}
        if len(fwd) > 2 and fwd[1] == ":":  # Windows: c:/..., and Git Bash's /c/...
            variants |= {fwd[0].lower() + fwd[1:], "/" + fwd[0].lower() + fwd[2:]}
        for variant in sorted(variants, key=len, reverse=True):
            text = text.replace(json.dumps(variant)[1:-1], token)
    # Whatever escaping a path went through (a dict printed inside a string, a truncated command), the
    # account name in a home folder path does not survive.
    user = re.escape(Path.home().name)
    text = re.sub(r"(?i)(users|home)((?:\\|/)+)" + user + r"(?![\w.-])", r"\1\2<user>", text)
    # Claude Code names its project folders after the path, with dashes: C--Users-<name>-AppData-...
    text = re.sub(r"(?i)\b(users|home)-" + user + r'(?=-|")', r"\1-<user>", text)
    # A tool log cut at a fixed length can end inside the name ("C:/Users/dav"): hide that start too.
    name = Path.home().name
    starts = "|".join(re.escape(name[:n]) for n in range(len(name) - 1, 0, -1))
    if starts:
        text = re.sub(r"(?i)(users|home)((?:\\|/)+)(?:" + starts + r')(?=")', r"\1\2<user>", text)
    return json.loads(text)


def plan(es: evalset.EvalSet, conditions: list[str], repeats: int, cases: list[str] | None = None,
         split: str = "all") -> list[dict]:
    jobs = []
    for r in range(1, repeats + 1):
        for c in es.cases:
            if cases and c.id not in cases:
                continue
            if split != "all" and c.split != split:
                continue
            for cond in conditions:
                jobs.append({"condition": cond, "case": c.id, "repeat": r})
    return jobs


def execute(es: evalset.EvalSet, jobs: list[dict], specs: dict[str, agent.RunSpec], model: str,
            effort: str | None, timeout_s: int, max_budget_usd: float | None, parallel: int,
            keep_workspaces: bool = False, log=print) -> list[dict]:
    total = len(jobs)

    def one(idx_job):
        idx, job = idx_job
        case = es.case(job["case"])
        base = Path(tempfile.mkdtemp(prefix="skill-evals-"))
        workspace, scratch = base / "project", base / "scratch"
        scratch.mkdir()
        evalset.materialise(case, workspace)
        cmd = agent.build_command(specs[job["condition"]], case.prompt, scratch, model, effort, max_budget_usd)
        out = agent.run(cmd, workspace, timeout_s)
        record = {**job, "output": scrub(out.to_dict(), machine_paths(workspace, es.root))}
        if keep_workspaces:
            record["kept_at"] = str(base)
        else:
            shutil.rmtree(base, ignore_errors=True)
        status = f"{len(out.findings)} findings" if out.ok else f"FAILED ({out.error[:80]})"
        cost = f"${out.cost_usd:.3f}" if out.cost_usd is not None else "$?"
        log(f"[{idx}/{total}] {job['condition']:<14} {job['case']:<34} #{job['repeat']}: {status}, {cost}, "
            f"{out.wall_s or out.duration_s or 0:.0f}s")
        return record

    with ThreadPoolExecutor(max_workers=max(1, parallel)) as pool:
        return list(pool.map(one, enumerate(jobs, 1)))


def score_runs(es: evalset.EvalSet, runs: list[dict], judge: scoring.Judge | None = None) -> None:
    for run in runs:
        out = agent.RunOutput.from_dict(run["output"])
        case = es.case(run["case"])
        if not out.ok:
            run["score"] = None
            continue
        reported = [scoring.Reported.from_dict(f) for f in out.findings]
        for r in reported:
            r.file = scoring.normalise_path(r.file, WORKSPACE)
        s = scoring.score_case(case, reported, out.verdict, es.out_of_scope, judge)
        run["score"] = {"found": s.found, "missed": s.missed, "verdict_ok": s.verdict_ok,
                        "decisions": [d.__dict__ for d in s.decisions]}


def _case_score(es: evalset.EvalSet, run: dict) -> scoring.CaseScore | None:
    sc = run.get("score")
    if not sc:
        return None
    case = es.case(run["case"])
    return scoring.CaseScore(case_id=case.id, expected_ids=[m.id for m in case.expected], found=sc["found"],
                             decisions=[scoring.Decision(**d) for d in sc["decisions"]],
                             verdict_ok=sc["verdict_ok"])


def summarise(es: evalset.EvalSet, runs: list[dict], conditions: list[str]) -> dict:
    summary = {}
    for cond in conditions:
        mine = [r for r in runs if r["condition"] == cond]
        repeats = sorted({r["repeat"] for r in mine})
        per_repeat, by_run_scores = [], []
        for rep in repeats:
            rs = [r for r in mine if r["repeat"] == rep]
            scores = [s for s in (_case_score(es, r) for r in rs) if s]
            by_run_scores.append(scores)
            m = scoring.micro(scores)
            outs = [r["output"] for r in rs]
            m["failed_runs"] = sum(1 for o in outs if not o["ok"])
            m["cost_usd"] = sum(o.get("cost_usd") or 0 for o in outs)
            m["duration_s"] = sum(o.get("wall_s") or o.get("duration_s") or 0 for o in outs)
            m["tokens"] = sum(sum((o.get("tokens") or {}).values()) for o in outs)
            m["output_tokens"] = sum((o.get("tokens") or {}).get("output", 0) for o in outs)
            m["subagents"] = sum(o.get("subagents") or 0 for o in outs)
            m["permission_denials"] = sum(o.get("permission_denials") or 0 for o in outs)
            per_repeat.append(m)
        decided = {}
        for r in mine:
            for d in (r.get("score") or {}).get("decisions", []):
                decided[d["decided_by"]] = decided.get(d["decided_by"], 0) + 1
        keys = METRICS + ("cost_usd", "duration_s", "tokens", "output_tokens", "subagents")
        summary[cond] = {
            "repeats": len(repeats),
            "per_repeat": per_repeat,
            "metrics": {k: scoring.spread([m[k] for m in per_repeat]) for k in keys},
            "decided_by": decided,
            "hit_rates": scoring.hit_rates(by_run_scores),
            "failed_runs": sum(m["failed_runs"] for m in per_repeat),
        }
    return summary


def write_outputs(out_dir: Path, results: dict, es: evalset.EvalSet) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "results.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
    (out_dir / "chart.svg").write_text(report.svg_chart(results), encoding="utf-8")
    (out_dir / "report.md").write_text(report.markdown(results, es, chart="chart.svg"), encoding="utf-8")


def evaluate(es: evalset.EvalSet, conditions: list[str], repeats: int, model: str, *, effort=None,
             timeout_s=900, max_budget_usd=None, parallel=2, judge_model=None, cases=None, split="all",
             skill_override: Path | None = None, keep_workspaces=False, log=print) -> dict:
    """Run, score and summarise; returns the results document (also used by tune.py)."""
    specs = {c: agent.RunSpec.from_condition(c, es.conditions[c], es.root,
                                             skill_override if c != "baseline" else None) for c in conditions}
    jobs = plan(es, conditions, repeats, cases, split)
    runs = execute(es, jobs, specs, model, effort, timeout_s, max_budget_usd, parallel, keep_workspaces, log)
    ledger: list = []
    judge = None
    if judge_model:
        from judge import make_judge
        judge = make_judge(judge_model, Path(tempfile.gettempdir()), ledger)
    score_runs(es, runs, judge)
    return {
        "schema": 1,
        "evalset": es.path.relative_to(es.root).as_posix() if es.root in es.path.parents else str(es.path),
        "skill": _rel(skill_override, es.root) if skill_override else es.skill,
        "created": dt.datetime.now().isoformat(timespec="seconds"),
        "model": model, "effort": effort, "repeats": repeats, "judge": judge_model,
        "conditions": {c: es.conditions[c] for c in conditions},
        "cases": [c.id for c in es.cases if (not cases or c.id in cases) and split in ("all", c.split)],
        "runs": runs,
        "judge_usage": ledger,
        "summary": summarise(es, runs, conditions),
    }


def _rel(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root).as_posix()
    except ValueError:
        return path.name


def rescore(results_path: Path, judge_model: str | None, evalset_path: str | None) -> tuple[dict, evalset.EvalSet]:
    results = json.loads(results_path.read_text(encoding="utf-8"))
    es = evalset.load(evalset_path or (evalset.find_root(results_path.parent) / results["evalset"]))
    ledger: list = []
    judge = None
    if judge_model:
        from judge import make_judge
        judge = make_judge(judge_model, Path(tempfile.gettempdir()), ledger)
    score_runs(es, results["runs"], judge)
    results["evalset"] = es.path.relative_to(es.root).as_posix() if es.root in es.path.parents else str(es.path)
    results["judge"] = judge_model
    results["judge_usage"] = ledger
    results["rescored"] = dt.datetime.now().isoformat(timespec="seconds")
    results["summary"] = summarise(es, results["runs"], list(results["conditions"]))
    return results, es


def retry_failed(results_path: Path, *, evalset_path: str | None = None, timeout_s=900, max_budget_usd=None,
                 parallel=2, judge_model=None, execute_fn=None, log=print) -> tuple[dict, evalset.EvalSet]:
    """Run again only the runs that failed (a usage limit, a timeout, no structured output), with the model and
    conditions recorded in the results; successful runs are kept as they are. Each replaced failure is listed in
    `retried` with its original error, so a reader can tell a retried run from a first-time one."""
    results = json.loads(results_path.read_text(encoding="utf-8"))
    es = evalset.load(evalset_path or (evalset.find_root(results_path.parent) / results["evalset"]))
    failed = [i for i, r in enumerate(results["runs"]) if not r["output"].get("ok")]
    results.setdefault("retried", [])
    if failed:
        jobs = [{k: results["runs"][i][k] for k in ("condition", "case", "repeat")} for i in failed]
        specs = {c: agent.RunSpec.from_condition(c, results["conditions"][c], es.root)
                 for c in sorted({j["condition"] for j in jobs})}
        new = (execute_fn or execute)(es, jobs, specs, results["model"], results.get("effort"), timeout_s,
                                      max_budget_usd, parallel, log=log)
        stamp = dt.datetime.now().isoformat(timespec="seconds")
        for i, job, record in zip(failed, jobs, new):
            old = results["runs"][i]["output"]
            # The CLI reports a usage limit as subtype "success" with the reason in the result text.
            text = re.sub(r"\s*·\s*resets.*$", "", (old.get("result_text") or "")[:160])  # no local time zone
            reason = " | ".join(x for x in (old.get("error", ""), text) if x)
            results["retried"].append({**job, "error": reason, "retried_at": stamp})
            results["runs"][i] = record
    ledger: list = []
    judge = None
    if judge_model:
        from judge import make_judge
        judge = make_judge(judge_model, Path(tempfile.gettempdir()), ledger)
    score_runs(es, results["runs"], judge)
    results["judge"] = judge_model
    results["judge_usage"] = ledger
    results["summary"] = summarise(es, results["runs"], list(results["conditions"]))
    return results, es


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("evalset", nargs="?", help="eval set (.json or .jsonl)")
    ap.add_argument("--skill", help="skill folder under test (overrides the eval set's 'skill')")
    ap.add_argument("--conditions", help="comma-separated condition names (default: all in the set)")
    ap.add_argument("--cases", help="comma-separated case ids (default: all)")
    ap.add_argument("--split", choices=["all", "train", "holdout"], default="all")
    ap.add_argument("--repeats", type=int, default=1, help="runs per case and condition (default 1)")
    ap.add_argument("--model", default="sonnet", help="model for the agent under test (default sonnet)")
    ap.add_argument("--effort", choices=["low", "medium", "high", "xhigh", "max"])
    ap.add_argument("--judge", metavar="MODEL", help="let an LLM judge place findings the rules could not")
    ap.add_argument("--parallel", type=int, default=2, help="agent runs at the same time (default 2)")
    ap.add_argument("--timeout", type=int, default=900, help="seconds per run (default 900)")
    ap.add_argument("--max-budget-usd", type=float, default=3.0, help="spending cap per run (default 3)")
    ap.add_argument("--out", help="output folder (default ./eval-results/<set>-<time>)")
    ap.add_argument("--keep-workspaces", action="store_true", help="keep each run's temporary project")
    ap.add_argument("--dry-run", action="store_true", help="print the planned commands and exit")
    ap.add_argument("--rescore", metavar="RESULTS_JSON", help="re-score recorded outputs; no agent runs")
    ap.add_argument("--retry-failed", metavar="RESULTS_JSON",
                    help="run again only the failed runs of a results file (e.g. stopped by a usage limit)")
    args = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):  # tables use ± and –; Windows consoles default to cp1252
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")

    if args.rescore:
        results, es = rescore(Path(args.rescore), args.judge, args.evalset)
        out_dir = Path(args.out) if args.out else Path(args.rescore).parent
        write_outputs(out_dir, results, es)
        print(report.summary_table(results))
        return 0
    if args.retry_failed:
        results, es = retry_failed(Path(args.retry_failed), evalset_path=args.evalset, timeout_s=args.timeout,
                                   max_budget_usd=args.max_budget_usd, parallel=args.parallel, judge_model=args.judge,
                                   log=lambda m: print(m, file=sys.stderr, flush=True))
        out_dir = Path(args.out) if args.out else Path(args.retry_failed).parent
        write_outputs(out_dir, results, es)
        print(report.summary_table(results))
        print(f"\nretried {len(results['retried'])} run(s); written: {out_dir / 'report.md'}")
        return 0
    if not args.evalset:
        ap.error("an eval set is required (or --rescore)")

    es = evalset.load(args.evalset, skill=args.skill)
    if args.skill:
        es.conditions.setdefault("with-skill", {"skills": [args.skill]})
    conditions = args.conditions.split(",") if args.conditions else list(es.conditions)
    unknown = [c for c in conditions if c not in es.conditions]
    if unknown:
        ap.error(f"unknown condition(s) {unknown}; the set defines {list(es.conditions)}")
    cases = args.cases.split(",") if args.cases else None
    skill_override = Path(args.skill).resolve() if args.skill else None

    if args.dry_run:
        specs = {c: agent.RunSpec.from_condition(c, es.conditions[c], es.root,
                                                 skill_override if c != "baseline" else None) for c in conditions}
        scratch = Path(tempfile.mkdtemp(prefix="skill-evals-dry-"))
        for job in plan(es, conditions, args.repeats, cases, args.split):
            cmd = agent.build_command(specs[job["condition"]], es.case(job["case"]).prompt, scratch, args.model,
                                      args.effort, args.max_budget_usd)
            shown = [a if len(a) < 120 else a[:117] + "..." for a in cmd]
            print(f"{job['condition']} / {job['case']} #{job['repeat']}:\n  " + " ".join(shown))
        return 0

    results = evaluate(es, conditions, args.repeats, args.model, effort=args.effort, timeout_s=args.timeout,
                       max_budget_usd=args.max_budget_usd, parallel=args.parallel, judge_model=args.judge,
                       cases=cases, split=args.split, skill_override=skill_override,
                       keep_workspaces=args.keep_workspaces, log=lambda m: print(m, file=sys.stderr, flush=True))
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M")
    out_dir = Path(args.out) if args.out else Path("eval-results") / f"{es.path.parent.name}-{stamp}"
    write_outputs(out_dir, results, es)
    print(report.summary_table(results))
    print(f"\nwritten: {out_dir / 'report.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
