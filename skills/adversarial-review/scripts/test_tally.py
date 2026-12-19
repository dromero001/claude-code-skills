import io
import json
import unittest
from contextlib import redirect_stdout
from unittest import mock

import tally

EV = ["shop/api.py:12 parse() raises KeyError for unknown sorts"]


def vote(verdict, evidence=EV, reproduced=False, reason="r", refuter="guard"):
    return {"refuter": refuter, "verdict": verdict, "evidence": evidence, "reproduced": reproduced, "reason": reason}


def claim(votes, severity="high", id_="F1"):
    return {"id": id_, "file": "a.py", "line": 3, "severity": severity, "claim": "c", "raised_by": ["code-reviewer"],
            "votes": votes}


class DecideTest(unittest.TestCase):
    def status(self, votes, severity="high"):
        d = tally.decide(claim(votes, severity))
        return d["status"], d["confidence"]

    def test_majority_refuted(self):
        self.assertEqual(("REFUTED", None), self.status([vote("REFUTED"), vote("REFUTED"), vote("STANDS")]))

    def test_unanimous_and_reproduced_is_high(self):
        self.assertEqual(("CONFIRMED", "HIGH"),
                         self.status([vote("STANDS", reproduced=True, refuter="reproduce"), vote("STANDS"),
                                      vote("STANDS")]))

    def test_unanimous_without_reproduction_is_medium(self):
        self.assertEqual(("CONFIRMED", "MEDIUM"), self.status([vote("STANDS")] * 3))

    def test_one_dissent_is_medium(self):
        self.assertEqual(("CONFIRMED", "MEDIUM"),
                         self.status([vote("STANDS", reproduced=True), vote("STANDS"), vote("REFUTED")]))

    def test_split_or_inconclusive_is_unverified_not_dropped(self):
        self.assertEqual(("UNVERIFIED", "LOW"), self.status([vote("STANDS"), vote("INCONCLUSIVE"), vote("REFUTED")]))
        self.assertEqual(("UNVERIFIED", "LOW"), self.status([vote("STANDS"), vote("REFUTED")]))
        self.assertEqual(("UNVERIFIED", "LOW"), self.status([]))

    def test_a_refutation_without_evidence_does_not_count(self):
        d = tally.decide(claim([vote("REFUTED", evidence=[]), vote("REFUTED", evidence=[" "]), vote("STANDS")]))
        self.assertEqual("UNVERIFIED", d["status"])
        self.assertEqual("refutation without evidence ignored", d["votes"][0]["note"])

    def test_reproduced_needs_evidence(self):
        d = tally.decide(claim([vote("STANDS", evidence=[], reproduced=True)] * 3))
        self.assertEqual(("CONFIRMED", "MEDIUM"), (d["status"], d["confidence"]))

    def test_only_the_reproduce_angle_can_mark_a_claim_reproduced(self):
        guard = [vote("STANDS", reproduced=True, refuter="guard"), vote("STANDS", refuter="premise")]
        self.assertEqual(("CONFIRMED", "MEDIUM"), self.status(guard))
        self.assertEqual(("CONFIRMED", "HIGH"), self.status(guard + [vote("STANDS", reproduced=True, refuter="reproduce")]))

    def test_true_but_accepted_by_a_document_is_its_own_status(self):
        votes = [vote("ACCEPTED", evidence=["docs/observability.md:89 a thrown call is not counted, by design"],
                      refuter="premise"), vote("STANDS", reproduced=True, refuter="reproduce"), vote("STANDS")]
        self.assertEqual(("ACCEPTED", None), self.status(votes))

    def test_an_acceptance_without_evidence_does_not_count(self):
        d = tally.decide(claim([vote("ACCEPTED", evidence=[]), vote("STANDS"), vote("STANDS")]))
        self.assertEqual(("CONFIRMED", "MEDIUM"), (d["status"], d["confidence"]))
        self.assertEqual("acceptance without evidence ignored", d["votes"][0]["note"])

    def test_a_majority_refutation_beats_an_acceptance(self):
        self.assertEqual(("REFUTED", None), self.status([vote("REFUTED"), vote("REFUTED"), vote("ACCEPTED")]))

    def test_a_narrowed_claim_is_at_most_medium_and_keeps_the_narrowing(self):
        votes = [vote("STANDS", reproduced=True, refuter="reproduce"), vote("STANDS"),
                 {**vote("STANDS"), "narrowed": "only on a fresh start of app and Prometheus together"}]
        d = tally.decide(claim(votes))
        self.assertEqual(("CONFIRMED", "MEDIUM"), (d["status"], d["confidence"]))
        self.assertEqual("only on a fresh start of app and Prometheus together", d["narrowed"])

    def test_a_confirmed_claim_labelled_latent_is_reported_as_latent(self):
        d = tally.decide({**claim([vote("STANDS")] * 3), "latent": True})
        self.assertEqual(("LATENT", "MEDIUM"), (d["status"], d["confidence"]))

    def test_a_single_vote_decides_a_low_severity_claim(self):
        self.assertEqual(("CONFIRMED", "MEDIUM"), self.status([vote("STANDS", refuter="premise")], "low"))
        self.assertEqual(("REFUTED", None), self.status([vote("REFUTED", refuter="premise")], "low"))

    def test_verdict_spellings_are_normalised(self):
        votes = [vote("not refuted"), vote("Stands"), vote("maybe")]
        self.assertEqual(["STANDS", "STANDS", "INCONCLUSIVE"], [v["verdict"] for v in tally.decide(claim(votes))["votes"]])


class TallyTest(unittest.TestCase):
    def doc(self):
        return {"change": "order paging", "reviewers": ["code-reviewer", "risk-reviewer"], "raw_findings": 5,
                "claims": [claim([vote("REFUTED", reason="SortBy is an enum of fixed column names")] * 3, "high", "F2"),
                           claim([vote("STANDS", reproduced=True, evidence=["page=1 returned ids 21..40"],
                                       refuter="reproduce")] * 3, "high", "F1"),
                           claim([vote("STANDS")] * 3, "low", "F3")],
                "judgement_calls": [{"file": "shop/orders.py", "claim": "page_for does two things"}]}

    def test_counts_order_and_verdict(self):
        r = tally.tally(self.doc())
        self.assertEqual({"claims": 3, "confirmed": 2, "refuted": 1, "unverified": 0, "accepted": 0, "latent": 0},
                         r["counts"])
        self.assertEqual(["F1", "F2", "F3"], [c["id"] for c in r["claims"]])
        self.assertEqual("CHANGES REQUIRED", r["verdict"])

    def test_only_low_severity_confirmed_claims_approve(self):
        doc = self.doc()
        doc["claims"] = doc["claims"][2:]
        self.assertEqual("APPROVED", tally.tally(doc)["verdict"])

    def test_markdown_shows_confirmed_refuted_with_reasons_and_judgement_calls(self):
        md = tally.markdown(tally.tally(self.doc()))
        self.assertIn("5 raw findings → 3 claims → **2 confirmed**, 1 refuted, 0 unverified", md)
        self.assertIn("### F1 [high] `a.py:3` — confidence HIGH", md)
        self.assertIn("- Votes: 3 stand · 0 refuted · 0 inconclusive (reproduced)", md)
        self.assertIn("| F2 `a.py:3`: c | code-reviewer | SortBy is an enum of fixed column names (shop/api.py:12", md)
        self.assertIn("## Judgement calls", md)
        self.assertTrue(md.rstrip().endswith("Verdict: CHANGES REQUIRED"))

    def test_accepted_and_latent_claims_are_reported_but_never_block(self):
        doc = self.doc()
        doc["claims"] = [
            claim([vote("ACCEPTED", evidence=["docs/adr/0004.md:12 retries are the caller's job"]), vote("STANDS")],
                  "high", "F4"),
            {**claim([vote("STANDS")] * 3, "medium", "F5"), "latent": True}]
        r = tally.tally(doc)
        self.assertEqual("APPROVED", r["verdict"])
        md = tally.markdown(r)
        self.assertIn("## True but accepted", md)
        self.assertIn("F4 [high] `a.py:3` — c (docs/adr/0004.md:12 retries are the caller's job)", md)
        self.assertIn("## Latent", md)
        self.assertIn("F5 [medium] `a.py:3` — c", md)

    def test_markdown_shows_how_a_narrowed_claim_really_holds(self):
        doc = self.doc()
        doc["claims"] = [claim([{**vote("STANDS"), "narrowed": "only on a fresh start"}] * 3, "low", "F6")]
        self.assertIn("- Holds only: only on a fresh start", tally.markdown(tally.tally(doc)))

    def test_cli_reads_stdin_as_utf8_whatever_the_console_code_page(self):
        doc = self.doc()
        doc["claims"][0]["votes"][0]["reason"] = "SortBy — an enum of fixed column names"
        stdin = io.TextIOWrapper(io.BytesIO(json.dumps(doc, ensure_ascii=False).encode("utf-8")), encoding="cp1252")
        out = io.StringIO()
        with mock.patch("sys.stdin", stdin), redirect_stdout(out):
            tally.main(["-"])
        self.assertIn("SortBy — an enum of fixed column names", out.getvalue())

    def test_cli_reads_stdin_and_prints_json(self):
        out = io.StringIO()
        with mock.patch("sys.stdin", io.StringIO(json.dumps(self.doc()))), redirect_stdout(out):
            tally.main(["-", "--json"])
        self.assertEqual("CHANGES REQUIRED", json.loads(out.getvalue())["verdict"])


if __name__ == "__main__":
    unittest.main()
