import unittest

from evalset import Case, Matcher
from scoring import (Reported, hit_rates, matches, micro, normalise_path, same_file, score_case, spread,
                     verdict_label, verdict_matches)


def m(id_, files=(), keywords=(), description=""):
    return Matcher(id=id_, description=description, files=list(files), keywords=[[k.lower() for k in g] for g in keywords])


def case(expected=(), non_issues=(), verdict=()):
    return Case(id="c1", title="a case", prompt="review", fixture={"files": {}}, expected=list(expected),
                non_issues=list(non_issues), expected_verdict=list(verdict))


def finding(file="", summary="", category="", evidence=""):
    return Reported(file=file, summary=summary, category=category, evidence=evidence)


class PathsTest(unittest.TestCase):
    def test_normalises_separators_line_suffixes_and_workspace_prefix(self):
        self.assertEqual("src/a/b.kt", normalise_path(r"C:\tmp\ws\src\a\B.kt:12:3", r"C:\tmp\ws"))
        self.assertEqual("src/a.py", normalise_path("./src/a.py"))
        self.assertEqual("src/a.py", normalise_path("`src/a.py`"))

    def test_same_file_matches_whole_segment_suffixes_either_way(self):
        full = "src/main/kotlin/com/bank/domain/Account.kt"
        self.assertTrue(same_file("domain/Account.kt", full))
        self.assertTrue(same_file("Account.kt", full))
        self.assertTrue(same_file(full, "domain/Account.kt"))
        self.assertFalse(same_file("Count.kt", full))
        self.assertFalse(same_file("", full))


class MatchTest(unittest.TestCase):
    def test_every_keyword_group_needs_one_alternative(self):
        matcher = m("e", ["Order.java"], [["entity", "jpa"], ["domain"]])
        self.assertTrue(matches(matcher, finding("x/Order.java", "Domain object is a JPA entity")))
        self.assertFalse(matches(matcher, finding("x/Order.java", "It is a JPA entity")))
        self.assertFalse(matches(matcher, finding("x/Other.java", "domain JPA entity")))

    def test_keywords_are_searched_in_category_summary_and_evidence(self):
        matcher = m("e", [], [["randomuuid"]])
        self.assertTrue(matches(matcher, finding("", "ids are random", evidence="crypto.randomUUID()")))


class ScoreCaseTest(unittest.TestCase):
    def setUp(self):
        self.case = case(
            expected=[m("direction", ["TransferMoney.kt"], [["adapter", "persistence"]]),
                      m("fee", ["LoanController.kt"], [["fee"]])],
            non_issues=[m("jdbc", ["PostgresRepo.kt"], [["jdbc", "sql"]])],
            verdict=["NOT YET"])

    def test_outcomes_of_each_kind(self):
        reported = [
            finding("app/TransferMoney.kt", "use case imports the persistence adapter"),
            finding("app/TransferMoney.kt", "depends on a concrete adapter class"),
            finding("adapter/PostgresRepo.kt", "adapter uses JDBC"),
            finding("adapter/Web.kt", "controller is too long"),
            finding("", "add an ArchUnit test"),
        ]
        s = score_case(self.case, reported, "NOT YET (2 violations)",
                       out_of_scope=[Matcher("", "guards", [], [["archunit"]])])
        self.assertEqual(["tp", "duplicate", "fp-trap", "fp-unexpected", "out-of-scope"],
                         [d.outcome for d in s.decisions])
        self.assertEqual({"rule"}, {d.decided_by for d in s.decisions if d.outcome != "fp-unexpected"})
        self.assertEqual("default", s.decisions[3].decided_by)
        self.assertEqual(["direction"], s.found)
        self.assertEqual(["fee"], s.missed)
        self.assertEqual((1, 2), (s.tp, s.fp))
        self.assertTrue(s.verdict_ok)

    def test_a_case_neutral_pattern_is_out_of_scope(self):
        c = case(expected=[m("a", ["A.py"], [["bug"]])])
        c.neutral = [Matcher("", "debatable: unbounded cache", ["A.py"], [["memory"]])]
        s = score_case(c, [finding("A.py", "the dict grows without bound (memory)")])
        self.assertEqual(("out-of-scope", "debatable: unbounded cache"), (s.decisions[0].outcome, s.decisions[0].ref))

    def test_an_expected_match_wins_over_a_non_issue(self):
        c = case(expected=[m("http", ["Refund.java"], [["resttemplate"]])],
                 non_issues=[m("tx", ["Refund.java"], [["transactional"]])])
        s = score_case(c, [finding("Refund.java", "uses RestTemplate and @Transactional")])
        self.assertEqual("tp", s.decisions[0].outcome)

    def test_a_finding_matching_two_expected_takes_the_one_not_yet_found(self):
        c = case(expected=[m("a", ["X.kt"], [["repository"]]), m("b", ["X.kt"], [["fee"]])])
        s = score_case(c, [finding("X.kt", "calls the repository"), finding("X.kt", "fee rule; calls repository")])
        self.assertEqual(["a", "b"], s.found)

    def test_judge_places_only_what_the_rules_could_not(self):
        asked = {}

        def judge(c, pending):
            asked.update(pending)
            return {i: {"expected_id": "fee", "reason": "same rule"} if "charge" in r.summary
                    else {"expected_id": None, "non_issue_id": None, "reason": "unrelated"}
                    for i, r in pending.items()}

        reported = [finding("TransferMoney.kt", "imports persistence adapter"),
                    finding("LoanController.kt", "late charge computed in controller"),
                    finding("Web.kt", "naming")]
        s = score_case(self.case, reported, judge=judge)
        self.assertEqual([1, 2], sorted(asked))
        self.assertEqual(("tp", "judge", "fee"), (s.decisions[1].outcome, s.decisions[1].decided_by, s.decisions[1].ref))
        self.assertEqual(("fp-unexpected", "judge"), (s.decisions[2].outcome, s.decisions[2].decided_by))
        self.assertEqual(["direction", "fee"], s.found)

    def test_judge_naming_an_already_found_expected_gives_a_duplicate(self):
        judge = lambda c, pending: {i: {"expected_id": "direction", "reason": "same"} for i in pending}  # noqa: E731
        s = score_case(self.case, [finding("TransferMoney.kt", "uses the persistence adapter"),
                                   finding("Other.kt", "bypasses the port")], judge=judge)
        self.assertEqual(["tp", "duplicate"], [d.outcome for d in s.decisions])

    def test_judge_unknown_ids_count_as_unexpected(self):
        judge = lambda c, pending: {i: {"expected_id": "nope", "reason": "?"} for i in pending}  # noqa: E731
        s = score_case(self.case, [finding("Z.kt", "something")], judge=judge)
        self.assertEqual("fp-unexpected", s.decisions[0].outcome)


class VerdictTest(unittest.TestCase):
    def test_label_is_the_leading_phrase(self):
        self.assertEqual("HEXAGONAL WITH EXCEPTIONS", verdict_label("Verdict: HEXAGONAL WITH EXCEPTIONS (1 trade-off)"))
        self.assertEqual("NOT YET", verdict_label("**NOT YET** — 3 violations"))

    def test_a_longer_verdict_does_not_match_a_shorter_expected_one(self):
        self.assertFalse(verdict_matches("HEXAGONAL WITH EXCEPTIONS", ["HEXAGONAL"]))
        self.assertTrue(verdict_matches("hexagonal. Nothing to report", ["HEXAGONAL"]))
        self.assertIsNone(verdict_matches("anything", []))


class MetricsTest(unittest.TestCase):
    def test_micro_average_over_cases(self):
        c1 = score_case(case(expected=[m("a", ["A.kt"], [["x"]]), m("b", ["B.kt"], [["y"]])]),
                        [finding("A.kt", "x"), finding("C.kt", "z")])
        c2 = score_case(case(expected=[m("c", ["C.kt"], [["w"]])]), [finding("C.kt", "w")])
        r = micro([c1, c2])
        self.assertEqual((2, 1, 3), (r["tp"], r["fp"], r["expected"]))
        self.assertAlmostEqual(2 / 3, r["precision"])
        self.assertAlmostEqual(2 / 3, r["recall"])
        self.assertAlmostEqual(2 / 3, r["f1"])
        self.assertEqual(0.5, r["fp_per_case"])

    def test_planted_false_alarms_are_counted_apart_from_other_false_positives(self):
        c1 = score_case(case(non_issues=[m("trap", ["A.kt"], [["race"]])]),
                        [finding("A.kt", "a race"), finding("A.kt", "a race again"), finding("B.kt", "other")])
        c2 = score_case(case(), [])
        r = micro([c1, c2])
        self.assertEqual((2, 3), (r["fp_trap"], r["fp"]))
        self.assertEqual(1.0, r["traps_per_case"])
        self.assertEqual(1.5, r["fp_per_case"])

    def test_a_healthy_case_reported_clean_is_precise_and_has_no_recall(self):
        r = micro([score_case(case(), [])])
        self.assertEqual(1.0, r["precision"])
        self.assertIsNone(r["recall"])
        self.assertIsNone(r["f1"])

    def test_spread_ignores_undefined_values(self):
        s = spread([0.5, None, 1.0])
        self.assertEqual((2, 0.75, 0.5, 1.0), (s["n"], s["mean"], s["min"], s["max"]))
        self.assertAlmostEqual(0.3536, s["sd"], places=3)
        self.assertEqual(0.0, spread([0.4])["sd"])
        self.assertIsNone(spread([None])["mean"])

    def test_hit_rates_per_expected_finding(self):
        c = case(expected=[m("a", ["A.kt"], [["x"]]), m("b", ["B.kt"], [["y"]])])
        run1 = [score_case(c, [finding("A.kt", "x")])]
        run2 = [score_case(c, [finding("A.kt", "x"), finding("B.kt", "y")])]
        self.assertEqual({"c1": {"a": 1.0, "b": 0.5}}, hit_rates([run1, run2]))


if __name__ == "__main__":
    unittest.main()
