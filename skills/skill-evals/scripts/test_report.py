"""Scoring of recorded runs, summaries and the report — all from fake agent outputs, no CLI calls."""

import json
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import evalset
import report
import run_evals

SET = {
    "out_of_scope": [{"description": "guards", "keywords": [["archunit"]]}],
    "cases": [
        {"id": "broken", "title": "Broken", "fixture": {"files": {"src/app/UseCase.kt": "", "src/web/Ctl.kt": ""}},
         "expected": [{"id": "dir", "description": "use case imports adapter", "file": "app/UseCase.kt",
                       "keywords": [["adapter"]]}],
         "non_issues": [{"id": "spring", "description": "spring in controller", "file": "web/Ctl.kt",
                         "keywords": [["spring"]]}],
         "expected_verdict": "NOT YET"},
        {"id": "healthy", "title": "Healthy", "split": "holdout", "fixture": {"files": {"src/x.py": ""}},
         "expected": [], "expected_verdict": "HEXAGONAL"},
    ],
}


def output(findings, verdict, cost=0.1, ok=True):
    return {"ok": ok, "findings": findings, "verdict": verdict, "error": "" if ok else "timeout",
            "cost_usd": cost, "duration_s": 10.0, "tokens": {"input": 100, "output": 50}, "num_turns": 3,
            "subagents": 0, "permission_denials": 0, "denied": [], "models": ["m"], "result_text": ""}


def make_results(es, runs, conditions=("baseline", "with-skill")):
    run_evals.score_runs(es, runs)
    return {"schema": 1, "evalset": "set.json", "skill": "skills/x", "created": "2026-12-19T10:00:00",
            "model": "sonnet", "effort": None, "repeats": max(r["repeat"] for r in runs), "judge": None,
            "conditions": {c: {} for c in conditions}, "cases": ["broken", "healthy"], "runs": runs,
            "judge_usage": [], "summary": run_evals.summarise(es, runs, list(conditions))}


def fake_runs():
    good = [{"file": "<workspace>/src/app/UseCase.kt", "summary": "imports the persistence adapter"}]
    noisy = good + [{"file": "src/web/Ctl.kt", "line": 4, "summary": "Spring annotations in controller"}]
    return [
        {"condition": "baseline", "case": "broken", "repeat": 1, "output": output(noisy, "NOT YET")},
        {"condition": "baseline", "case": "healthy", "repeat": 1,
         "output": output([{"file": "src/x.py", "summary": "uses datetime"}], "NOT YET")},
        {"condition": "baseline", "case": "broken", "repeat": 2, "output": output([], "HEXAGONAL")},
        {"condition": "baseline", "case": "healthy", "repeat": 2, "output": output([], "HEXAGONAL")},
        {"condition": "with-skill", "case": "broken", "repeat": 1, "output": output(good, "NOT YET (1)")},
        {"condition": "with-skill", "case": "healthy", "repeat": 1,
         "output": output([{"file": "", "summary": "add an ArchUnit test"}], "HEXAGONAL")},
        {"condition": "with-skill", "case": "broken", "repeat": 2, "output": output(good, "NOT YET")},
        {"condition": "with-skill", "case": "healthy", "repeat": 2, "output": output([], "", ok=False)},
    ]


class SummaryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = Path(tempfile.mkdtemp())
        (tmp / ".git").mkdir()
        (tmp / "set.json").write_text(json.dumps(SET), encoding="utf-8")
        cls.es = evalset.load(tmp / "set.json")
        cls.results = make_results(cls.es, fake_runs())

    def test_workspace_prefixed_paths_match_the_ground_truth(self):
        first = self.results["runs"][0]["score"]
        self.assertEqual(["dir"], first["found"])
        self.assertEqual(["tp", "fp-trap"], [d["outcome"] for d in first["decisions"]])

    def test_failed_runs_are_excluded_and_counted(self):
        s = self.results["summary"]["with-skill"]
        self.assertIsNone(self.results["runs"][-1]["score"])
        self.assertEqual(1, s["failed_runs"])
        self.assertEqual(1, s["per_repeat"][1]["failed_runs"])

    def test_metrics_per_repeat_and_spread(self):
        base = self.results["summary"]["baseline"]
        self.assertEqual([1 / 3, None], [m["precision"] if m["tp"] else None for m in base["per_repeat"]])
        self.assertEqual({"n": 2, "mean": 0.5, "min": 0.0, "max": 1.0}, {k: base["metrics"]["recall"][k]
                                                                       for k in ("n", "mean", "min", "max")})
        self.assertEqual({"broken": {"dir": 0.5}, "healthy": {}}, base["hit_rates"])
        skill = self.results["summary"]["with-skill"]
        self.assertEqual(1.0, skill["metrics"]["precision"]["mean"])
        self.assertEqual(1.0, skill["metrics"]["verdict_accuracy"]["mean"])
        self.assertAlmostEqual(0.2, base["per_repeat"][0]["cost_usd"])
        self.assertEqual({"rule": 2, "default": 1}, base["decided_by"])

    def test_summary_table_shows_mean_spread_and_range(self):
        table = report.summary_table(self.results)
        self.assertIn("| Recall | 0.50 ± 0.71 (0.00–1.00) | 1.00 |", table)
        self.assertIn("| Failed runs | 0 | 1 |", table)

    def test_markdown_report_lists_cases_misses_and_false_positives(self):
        md = report.markdown(self.results, self.es)
        self.assertIn("| broken | train | 1 | 0.5/1 · 0.5 · verdict ~ | 1/1 · 0 · verdict ✓ |", md)
        self.assertIn("`broken` / **dir** (50%) — use case imports adapter", md)
        self.assertIn("(trap `spring`, rule) `src/web/Ctl.kt:4` — Spring annotations in controller", md)
        self.assertIn("Failed runs (excluded from the metrics):", md)
        self.assertIn("![Recall, precision and F1 per condition](chart.svg)", md)

    def test_svg_chart_is_well_formed_with_one_bar_per_condition_and_metric(self):
        svg = report.svg_chart(self.results)
        root = ET.fromstring(svg)
        bars = [p for p in root.iter("{http://www.w3.org/2000/svg}path") if p.get("class", "").startswith("s")]
        self.assertEqual(6, len(bars))
        self.assertIn("prefers-color-scheme: dark", svg)
        self.assertIn("baseline — Recall: 0.50 (min 0.00, max 1.00, n=2)", svg)

    def test_rescore_reads_recorded_outputs_without_running_agents(self):
        tmp = Path(tempfile.mkdtemp())
        (tmp / "results.json").write_text(json.dumps(self.results), encoding="utf-8")
        again, _ = run_evals.rescore(tmp / "results.json", None, str(self.es.path))
        self.assertEqual(self.results["summary"], again["summary"])
        self.assertIn("rescored", again)

    def test_retry_failed_reruns_only_the_failed_runs_and_records_them(self):
        tmp = Path(tempfile.mkdtemp())
        (tmp / "results.json").write_text(json.dumps(self.results), encoding="utf-8")
        calls = []

        def fake_execute(es, jobs, specs, model, effort, *args, **kwargs):
            calls.append((jobs, sorted(specs), model))
            return [{**j, "output": output([], "HEXAGONAL")} for j in jobs]

        again, _ = run_evals.retry_failed(tmp / "results.json", evalset_path=str(self.es.path),
                                          execute_fn=fake_execute, log=lambda m: None)
        self.assertEqual([([{"condition": "with-skill", "case": "healthy", "repeat": 2}], ["with-skill"], "sonnet")],
                         calls)
        self.assertEqual(0, again["summary"]["with-skill"]["failed_runs"])
        self.assertTrue(again["runs"][-1]["output"]["ok"])
        self.assertEqual(self.results["runs"][:-1], again["runs"][:-1])
        self.assertEqual([{"condition": "with-skill", "case": "healthy", "repeat": 2, "error": "timeout"}],
                         [{k: v for k, v in r.items() if k != "retried_at"} for r in again["retried"]])
        self.assertIn("- Retried runs (failed for reasons outside the agent, run again): 1 — errors: timeout",
                      report.markdown(again, self.es))

    def test_retry_failed_with_nothing_failed_runs_nothing(self):
        tmp = Path(tempfile.mkdtemp())
        ok_runs = [r for r in json.loads(json.dumps(self.results["runs"])) if r["output"]["ok"]]
        (tmp / "results.json").write_text(json.dumps({**self.results, "runs": ok_runs}), encoding="utf-8")
        again, _ = run_evals.retry_failed(tmp / "results.json", evalset_path=str(self.es.path),
                                          execute_fn=lambda *a, **k: self.fail("nothing to run"), log=lambda m: None)
        self.assertEqual([], again.get("retried", []))


class ScrubTest(unittest.TestCase):
    def test_machine_paths_are_replaced_in_every_spelling(self):
        data = {"a": r"C:\Users\me\tmp\ws\src\A.kt", "b": "C:/Users/me/tmp/ws/src/B.kt", "c": "/c/Users/me/tmp/ws/x",
                "d": "C:/Users/me/repo/skills/s/scripts/x.py"}
        out = run_evals.scrub(data, {r"C:\Users\me\tmp\ws": "<workspace>", r"C:\Users\me\repo": "<repo>"})
        self.assertEqual({"a": r"<workspace>\src\A.kt", "b": "<workspace>/src/B.kt", "c": "<workspace>/x",
                          "d": "<repo>/skills/s/scripts/x.py"}, out)


class MachinePathsTest(unittest.TestCase):
    def test_workspace_first_then_its_folder_temp_repo_and_home(self):
        ws = Path(tempfile.gettempdir()) / "skill-evals-x" / "project"
        reps = run_evals.machine_paths(ws, Path("/repo"))
        self.assertEqual(["<workspace>", "<tmp>/run", "<tmp>", "<repo>", "~"], list(reps.values()))
        out = run_evals.scrub({"a": str(ws / "A.kt"), "b": str(ws.parent / "scratch")}, reps)
        self.assertEqual("<workspace>", out["a"][:11])
        self.assertTrue(out["b"].startswith("<tmp>/run"))


class HomeNameTest(unittest.TestCase):
    def test_the_account_name_is_hidden_in_any_escaping(self):
        name = Path.home().name
        data = {"a": "Read: {'file_path': 'C:\\\\Users\\\\" + name + "\\\\AppData'}", "b": f"/home/{name}/x",
                "c": f"C:/Users/{name}2/x"}
        out = run_evals.scrub(data, {})
        self.assertEqual("Read: {'file_path': 'C:\\\\Users\\\\<user>\\\\AppData'}", out["a"])
        self.assertEqual("/home/<user>/x", out["b"])
        self.assertEqual(f"C:/Users/{name}2/x", out["c"])

    def test_the_account_name_is_hidden_in_a_project_folder_name(self):
        name = Path.home().name
        out = run_evals.scrub({"a": f"~/.claude/projects/C--Users-{name}-AppData-Local", "b": f"C--Users-{name}2-x"}, {})
        self.assertEqual("~/.claude/projects/C--Users-<user>-AppData-Local", out["a"])
        self.assertEqual(f"C--Users-{name}2-x", out["b"])

    def test_a_home_path_cut_short_by_the_tool_log_does_not_leak_the_start_of_the_name(self):
        name = Path.home().name
        data = {"log": ["Bash: python C:/Users/" + name[:3], "Read: C:\\Users\\" + name[:1]],
                "kept": "C:/Users/" + name[:3] + "x/y"}
        out = run_evals.scrub(data, {})
        self.assertEqual(["Bash: python C:/Users/<user>", "Read: C:\\Users\\<user>"], out["log"])
        self.assertEqual("C:/Users/" + name[:3] + "x/y", out["kept"])


class PlanTest(unittest.TestCase):
    def test_jobs_cover_repeats_cases_and_conditions_with_filters(self):
        tmp = Path(tempfile.mkdtemp())
        (tmp / ".git").mkdir()
        (tmp / "set.json").write_text(json.dumps(SET), encoding="utf-8")
        es = evalset.load(tmp / "set.json")
        self.assertEqual(8, len(run_evals.plan(es, ["baseline", "with-skill"], 2)))
        holdout = run_evals.plan(es, ["baseline"], 1, split="holdout")
        self.assertEqual([{"condition": "baseline", "case": "healthy", "repeat": 1}], holdout)
        self.assertEqual(1, len(run_evals.plan(es, ["baseline"], 1, cases=["broken"])))


if __name__ == "__main__":
    unittest.main()
