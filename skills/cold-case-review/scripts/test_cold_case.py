"""Tests of cold_case.py on a small repository made for them.   python -m unittest test_cold_case"""

import contextlib
import copy
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cold_case as cc  # noqa: E402

BEFORE = "LIMIT = 30\n\n\ndef cancel(t):\n    delete(t)\n\n\ndef untouched():\n    return 1\n"
AFTER = "LIMIT = 120\n\n\ndef cancel(t):\n    if t.age < LIMIT:\n        t.status = \"cancelled\"\n\n\ndef untouched():\n    return 1\n"
ADR = "# 4. Keep cancelled transfers\n\nWe keep the row because **auditors** need\nthe `history` of every transfer.\n"


def git(folder, *args):
    who = ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false"]
    return subprocess.run(["git", "-C", str(folder), *who, *args], check=True, capture_output=True, text=True).stdout.strip()


class ColdCaseTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        cls.root = Path(cls._tmp.name) / "repo"
        (cls.root / "docs").mkdir(parents=True)
        git(cls.root, "init", "-q", "-b", "main")
        cls.write("bank.py", BEFORE)
        cls.write("docs/adr 4.md", ADR)
        git(cls.root, "add", "."), git(cls.root, "commit", "-qm", "start")
        cls.base = git(cls.root, "rev-parse", "HEAD")
        git(cls.root, "switch", "-qc", "change")
        cls.write("bank.py", AFTER)
        cls.write("conf.py", 'password = "hunter2hunter2"\nKEY = "AKIAABCDEFGHIJKLMNOP"\nurl = "db://ana:s3cr3t@host"\n<b>```\n')
        git(cls.root, "add", "."), git(cls.root, "commit", "-qm", "Cancel within two hours, as support asked")
        cls.head = git(cls.root, "rev-parse", "HEAD")
        git(cls.root, "switch", "-q", "main")
        cls.write("later.py", "x = 1\n")
        git(cls.root, "add", "."), git(cls.root, "commit", "-qm", "main moves on")
        cls.moved = git(cls.root, "rev-parse", "HEAD")

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    @classmethod
    def write(cls, name, text):
        (cls.root / name).write_text(text, encoding="utf-8", newline="\n")

    def setUp(self):
        self._out = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self._out.cleanup)
        self.out = Path(self._out.name)
        (self.out / "ticket.txt").write_text("A customer can cancel a transfer within one hour.\n", encoding="utf-8")
        self.data = {
            "kind": "change", "lang": "en", "title": "Cancel <transfers>", "summary": "One.\n\nTwo.", "base": self.moved, "head": self.head,
            "url": "https://github.com/acme/bank",
            "sources": [{"id": "S1", "label": "BANK-7", "file": "ticket.txt"}, {"id": "S2", "label": "ADR 4", "path": "docs/adr 4.md"},
                        {"id": "S3", "label": "Commit", "commit": self.head}],
            "decisions": [{"title": "Rows stay", "what": "The status changes.", "evidence": [{"file": "bank.py", "lines": "5-6"}],
                           "motive": {"status": "documented", "source": "S2", "quote": "auditors need the history of every transfer"},
                           "alternative": "Delete.", "consequence": "Filter by status.", "contested": ["costly"]}],
            "deviations": [{"status": "different", "title": "Two hours", "source": "S1", "quote": "within one hour", "found": "120.",
                            "evidence": [{"file": "bank.py", "lines": 1}]}],
            "risks": [{"severity": "low", "title": "L", "scenario": "s", "mitigation": "m", "evidence": [{"file": "bank.py", "lines": "9-10"}]},
                      {"severity": "high", "title": "H", "scenario": "s", "mitigation": "m", "evidence": [{"file": "bank.py", "lines": "5"}]}],
            "questions": ["Why two hours?"], "not_examined": ["Nothing"],
        }

    def case(self, **changes):
        data = copy.deepcopy(self.data)
        data.update(changes)
        return cc.Case(data, cc.Repo(str(self.root)), self.out)

    def with_decision(self, **changes):
        return self.case(decisions=[{**copy.deepcopy(self.data["decisions"][0]), **changes}])

    def assertRefused(self, case, words):
        self.assertTrue(any(words in e for e in case.errors), case.errors)

    def run_main(self, *args, data=None):
        path = self.out / "case.json"
        path.write_text(json.dumps(data or self.data), encoding="utf-8")
        shown = io.StringIO()
        with contextlib.redirect_stdout(shown), contextlib.redirect_stderr(shown):
            code = cc.main([args[0], str(path), "--repo", str(self.root), *args[1:]])
        return code, shown.getvalue()

    def test_a_true_case_holds_up(self):
        self.assertEqual(self.case().errors, [])

    def test_the_code_comes_from_the_commit_and_not_from_the_working_copy(self):
        piece = self.case().data["decisions"][0]["evidence"][0]
        self.assertEqual(piece["_code"], 'if t.age < LIMIT:\n    t.status = "cancelled"')

    def test_blank_lines_at_the_ends_are_left_out(self):
        piece = self.with_decision(evidence=[{"file": "bank.py", "lines": "3-8"}]).data["decisions"][0]["evidence"][0]
        self.assertEqual((piece["_lines"], piece["_code"].split("\n")[0]), ((4, 6), "def cancel(t):"))

    def test_the_name_of_the_files_keeps_the_letters_without_their_accents(self):
        self.assertEqual(cc.slug("Métricas: año 2"), "metricas-ano-2")

    def test_the_base_is_where_the_branch_started(self):
        self.assertEqual(self.case().base, self.base)

    def test_removed_code_is_read_from_the_base(self):
        case = self.with_decision(evidence=[{"file": "bank.py", "lines": "5", "side": "base"}])
        self.assertEqual(case.errors, [])
        self.assertEqual(case.data["decisions"][0]["evidence"][0]["_code"], "delete(t)")
        self.assertIn("before the change", cc.to_markdown(case))

    def test_refuses_an_invented_quote(self):
        self.assertRefused(self.with_decision(motive={"status": "documented", "source": "S2", "quote": "because it is much faster"}), "not in source S2")

    def test_a_quote_may_skip_words_but_every_piece_has_to_be_there(self):
        good = {"status": "documented", "source": "S2", "quote": "We keep the row […] history of every transfer"}
        self.assertEqual(self.with_decision(motive=good).errors, [])
        self.assertRefused(self.with_decision(motive={**good, "quote": "We keep the row … for ever and ever"}), "not in source")

    def test_refuses_a_quote_too_short_to_prove_anything(self):
        self.assertRefused(self.with_decision(motive={"status": "documented", "source": "S2", "quote": "the row"}), "at least")

    def test_quotes_a_commit_message(self):
        self.assertEqual(self.with_decision(motive={"status": "documented", "source": "S3", "quote": "as support asked"}).errors, [])

    def test_refuses_sources_that_cannot_be_read(self):
        self.assertRefused(self.case(sources=self.data["sources"] + [{"id": "S9", "path": "docs/none.md"}]), "S9: cannot be read")

    def test_refuses_lines_and_files_that_do_not_exist(self):
        for evidence, words in (({"file": "bank.py", "lines": "5-99"}, "do not exist"), ({"file": "bank.py", "lines": "6-5"}, "do not exist"),
                                ({"file": "bank.py", "lines": "2-3"}, "blank"), ({"file": "none.py", "lines": "1"}, "not in the commit"),
                                ({"file": "later.py", "lines": "1"}, "not in the commit")):
            with self.subTest(evidence):
                self.assertRefused(self.with_decision(evidence=[evidence]), words)

    def test_refuses_a_decision_that_is_not_of_this_change(self):
        self.assertRefused(self.with_decision(evidence=[{"file": "bank.py", "lines": "9-10"}]), "lines this change touches")

    def test_one_piece_of_evidence_in_the_change_is_enough(self):
        self.assertEqual(self.with_decision(evidence=[{"file": "bank.py", "lines": "9-10"}, {"file": "bank.py", "lines": "1"}]).errors, [])

    def test_an_application_has_no_base_and_may_show_any_line(self):
        decision = {**self.data["decisions"][0], "evidence": [{"file": "bank.py", "lines": "9-10"}]}
        self.assertEqual(self.case(kind="application", base=None, decisions=[decision]).errors, [])

    def test_refuses_too_many_decisions(self):
        self.assertRefused(self.case(decisions=[copy.deepcopy(self.data["decisions"][0]) for _ in range(9)]), "at most")

    def test_refuses_too_many_risks(self):
        self.assertRefused(self.case(risks=[copy.deepcopy(self.data["risks"][0]) for _ in range(7)]), "want to discuss")

    def test_an_unknown_motive_needs_a_question(self):
        decision = {**self.data["decisions"][0], "motive": {"status": "unknown"}}
        self.assertRefused(self.case(decisions=[decision], questions=[]), "no question")
        self.assertEqual(self.case(decisions=[decision]).errors, [])

    def test_an_inferred_motive_says_what_suggests_it(self):
        self.assertRefused(self.with_decision(motive={"status": "inferred"}), '"text" is empty')

    def test_a_missing_requirement_needs_its_quote_but_no_code(self):
        missing = {"status": "missing", "title": "No email", "found": "Nothing sends it.", "source": "S1", "quote": "A customer can cancel"}
        self.assertEqual(self.case(deviations=[missing]).errors, [])
        self.assertRefused(self.case(deviations=[{**missing, "quote": ""}]), "needs a quote")

    def test_without_specification_it_says_so(self):
        decision = {**self.data["decisions"][0], "motive": {"status": "unknown"}}
        case = self.case(sources=[], deviations=[], decisions=[decision])
        self.assertEqual(case.errors, [])
        for text in (cc.to_markdown(case), cc.to_html(case)):
            self.assertIn("no specification to compare", text)

    def test_risks_go_from_high_to_low(self):
        self.assertEqual([r["title"] for r in self.case().data["risks"]], ["H", "L"])

    def test_a_revision_cannot_pass_for_an_option(self):
        with self.assertRaises(cc.CaseError):
            self.case(head="--output=x")

    def test_links_go_to_the_exact_lines_of_the_commit(self):
        case = self.case()
        piece = case.data["decisions"][0]["evidence"][0]
        self.assertEqual(case.link(piece), "https://github.com/acme/bank/blob/%s/bank.py#L5-L6" % self.head)
        case.data["url"] = "https://gitlab.com/acme/bank"
        self.assertEqual(case.link(piece), "https://gitlab.com/acme/bank/-/blob/%s/bank.py#L5-6" % self.head)
        case.data["url"] = "javascript:alert(1)"
        self.assertIsNone(case.link(piece))

    def test_hides_secrets_and_escapes_what_comes_from_the_code(self):
        case = self.with_decision(evidence=[{"file": "conf.py", "lines": "1-4"}])
        self.assertEqual(case.errors, [])
        page, text = cc.to_html(case), cc.to_markdown(case)
        for secret in ("hunter2", "AKIAABCD", "s3cr3t"):
            self.assertNotIn(secret, page + text)
        self.assertIn("&lt;b&gt;", page)
        self.assertNotIn("Cancel <transfers>", page)
        self.assertIn("hidden", page)
        self.assertIn("\n````", text)  # the fence is longer than the one in the code

    def test_the_same_lines_are_shown_once(self):
        case = self.case(risks=[{**self.data["risks"][0], "evidence": [{"file": "bank.py", "lines": "5-6"}]}])
        for text in (cc.to_markdown(case), cc.to_html(case)):
            self.assertEqual(text.count("t.age"), 1)
            self.assertEqual(text.count("shown above"), 1)

    def test_both_languages_have_the_same_texts(self):
        self.assertEqual(set(cc.TEXT["en"]), set(cc.TEXT["es"]))
        self.assertIn("Expediente", cc.to_markdown(self.case(lang="es")))

    def test_nothing_is_written_when_the_case_does_not_hold_up(self):
        data = copy.deepcopy(self.data)
        data["decisions"][0]["motive"]["quote"] = "a sentence nobody wrote"
        code, shown = self.run_main("build", "--out", str(self.out / "x"), data=data)
        self.assertEqual(code, 1, shown)
        self.assertFalse((self.out / "x").exists())

    def test_without_a_browser_the_rest_is_written(self):
        before = os.environ.get("COLD_CASE_BROWSER")
        os.environ["COLD_CASE_BROWSER"] = "no-such-browser"
        try:
            code, shown = self.run_main("build", "--out", str(self.out / "x"))
        finally:
            os.environ.pop("COLD_CASE_BROWSER") if before is None else os.environ.update(COLD_CASE_BROWSER=before)
        self.assertEqual(code, 3, shown)
        self.assertEqual(sorted(p.suffix for p in (self.out / "x").iterdir()), [".html", ".md"])

    def test_wrong_usage(self):
        self.assertEqual(self.run_main("check", data={**self.data, "head": "nope"})[0], 2)
        self.assertEqual(self.run_main("check", data={**self.data, "decisions": "x"})[0], 2)

    @unittest.skipUnless(cc.find_browser(), "no browser to print with")
    def test_prints_a_pdf(self):
        code, shown = self.run_main("build", "--out", str(self.out / "x"))
        self.assertEqual(code, 0, shown)
        self.assertEqual((self.out / "x" / "cancel-transfers.pdf").read_bytes()[:5], b"%PDF-")


if __name__ == "__main__":
    unittest.main()
