import json
import tempfile
import unittest
from pathlib import Path

import evalset
import tune
from test_report import SET, fake_runs, make_results


def summary(f1, recall=0.8, precision=0.8, sd=0.0, hit_rates=None):
    stat = lambda v: {"n": 2, "mean": v, "sd": sd, "min": v, "max": v}  # noqa: E731
    return {"metrics": {"f1": stat(f1), "recall": stat(recall), "precision": stat(precision)},
            "hit_rates": hit_rates or {"c1": {"a": 1.0, "b": 0.5}}}


class DecideTest(unittest.TestCase):
    def test_accepts_a_clear_regression_free_gain(self):
        d = tune.decide(summary(0.70), summary(0.80, recall=0.9), before_case_fp={"c1": 1}, after_case_fp={"c1": 0})
        self.assertTrue(d.accepted, d.reasons)
        self.assertAlmostEqual(0.10, d.gain)

    def test_rejects_a_gain_below_the_minimum(self):
        d = tune.decide(summary(0.70), summary(0.72), before_case_fp={}, after_case_fp={}, min_gain=0.03)
        self.assertFalse(d.accepted)
        self.assertIn("below the bar", d.reasons[0])

    def test_rejects_a_gain_inside_the_run_to_run_spread(self):
        d = tune.decide(summary(0.70, sd=0.15), summary(0.80, sd=0.05), before_case_fp={}, after_case_fp={})
        self.assertFalse(d.accepted)
        self.assertIn("spread 0.150", d.reasons[0])

    def test_rejects_when_recall_or_precision_drops(self):
        d = tune.decide(summary(0.70, recall=0.9), summary(0.80, recall=0.85, precision=0.95),
                        before_case_fp={}, after_case_fp={})
        self.assertEqual(["recall dropped 0.900 -> 0.850"], d.reasons)

    def test_rejects_a_finding_that_is_no_longer_found(self):
        after = summary(0.90, hit_rates={"c1": {"a": 0.0, "b": 1.0}})
        d = tune.decide(summary(0.70), after, before_case_fp={}, after_case_fp={})
        self.assertEqual(["regression: c1/a was found in 100% of runs, now never"], d.reasons)

    def test_rejects_a_case_that_gains_a_false_positive(self):
        d = tune.decide(summary(0.70), summary(0.90), before_case_fp={"c1": 0.5}, after_case_fp={"c1": 1.5})
        self.assertEqual(["regression: c1 false positives 0.5 -> 1.5 per run"], d.reasons)

    def test_rejects_an_edit_that_does_not_generalise_to_the_holdout(self):
        d = tune.decide(summary(0.70), summary(0.90), before_case_fp={}, after_case_fp={},
                        holdout_before=summary(0.80), holdout_after=summary(0.60))
        self.assertEqual(["holdout F1 dropped 0.800 -> 0.600 (the edit does not generalise)"], d.reasons)

    def test_undefined_f1_is_never_accepted(self):
        self.assertFalse(tune.decide(summary(None), summary(0.9), before_case_fp={}, after_case_fp={}).accepted)


ORIGINAL = "---\nname: demo\ndescription: d\n---\n# Demo\n\n" + "Check the imports of every layer.\n" * 6


class GuardTest(unittest.TestCase):
    def test_a_small_general_edit_passes(self):
        candidate = ORIGINAL + "Read recorded decisions before flagging a trade-off.\n"
        self.assertEqual([], tune.guard_candidate(ORIGINAL, candidate, {"TransferMoney"}))

    def test_renaming_the_skill_or_dropping_the_frontmatter_is_rejected(self):
        self.assertTrue(tune.guard_candidate(ORIGINAL, ORIGINAL.replace("name: demo", "name: other"), set()))
        self.assertTrue(tune.guard_candidate(ORIGINAL, "# Demo\n", set()))

    def test_growth_beyond_the_limit_is_rejected(self):
        problems = tune.guard_candidate(ORIGINAL, ORIGINAL + "x" * len(ORIGINAL), set())
        self.assertEqual(["the file grew by more than 40%"], problems)

    def test_naming_fixture_classes_is_rejected_unless_the_original_did(self):
        candidate = ORIGINAL + "Watch TransferMoney and Demo.\n"
        self.assertEqual(["it names fixture files or classes from the eval set: TransferMoney"],
                         tune.guard_candidate(ORIGINAL, candidate, {"TransferMoney", "Demo"}))


class ErrorsForTheProposerTest(unittest.TestCase):
    def setUp(self):
        tmp = Path(tempfile.mkdtemp())
        (tmp / ".git").mkdir()
        (tmp / "set.json").write_text(json.dumps(SET), encoding="utf-8")
        self.es = evalset.load(tmp / "set.json")
        self.results = make_results(self.es, fake_runs())

    def test_only_train_cases_are_shown_and_without_ids(self):
        errors = tune.collect_errors(self.results, self.es, "baseline")
        self.assertEqual([{"situation": "Broken", "missed_problem": "use case imports adapter",
                           "found_in_share_of_runs": 0.5}], errors["misses"])
        self.assertEqual([{"situation": "Broken", "reported": "Spring annotations in controller",
                           "why_wrong": "spring in controller"}], errors["false_positives"])
        prompt = tune.proposer_prompt(ORIGINAL, errors)
        self.assertNotIn("healthy", prompt.lower())
        self.assertIn("Never mention the situations", prompt)

    def test_case_false_positive_means_and_split_summaries(self):
        self.assertEqual({"broken": 0.5, "healthy": 0.5}, tune.case_fp_means(self.results, "baseline"))
        train = tune.split_summary(self.results, self.es, "baseline", "train")
        self.assertEqual({"broken": {"dir": 0.5}}, train["hit_rates"])
        self.assertIsNone(tune.split_summary(self.results, self.es, "nope", "train"))


if __name__ == "__main__":
    unittest.main()
