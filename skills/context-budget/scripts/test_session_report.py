import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import session_report as sr
from synth import SessionSynth, utc

SECRET = "TOP-SECRET-MESSAGE-TEXT"
CWD = "/work/shop"


def session(sid="s1", **kw) -> SessionSynth:
    return SessionSynth(sid, CWD, utc(2026, 12, 1, 9, 0, 0), **kw)


class Tmp(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.dir = Path(self._td.name)

    def tearDown(self):
        self._td.cleanup()

    def analyse(self, s: SessionSynth, **kw) -> dict:
        path = s.save(self.dir)
        return sr.analyse_session(sr.load_session(path), sr.Options(**kw))


class ParsingTest(Tmp):
    def test_a_response_split_over_several_records_counts_once(self):
        s = session()
        s.prompt()
        s.call("text", [("Read", {"file_path": f"{CWD}/a.py"}, "x" * 100),
                        ("Read", {"file_path": f"{CWD}/b.py"}, "y" * 100)])
        loaded = sr.load_session(s.save(self.dir))
        self.assertEqual(1, len(loaded.requests))
        self.assertEqual(3, sum(1 for r in s.records if r["type"] == "assistant") - 1)  # thinking+text+2 tools = 4

    def test_tokens_and_hit_ratio(self):
        s = session(base_tokens=10000)
        s.prompt()
        s.call()
        s.prompt(wait=20)
        s.call()
        rep = self.analyse(s)
        t = rep["tokens"]
        self.assertEqual(2, rep["requests"])
        self.assertEqual(2, rep["prompts"])
        self.assertGreater(t["cache_read"], 9000)
        self.assertAlmostEqual(t["cache_read"] / (t["input"] + t["cache_read"] + t["cache_write"]),
                               rep["cache_hit_ratio"], places=3)

    def test_prompts_are_counted_and_tool_results_are_not_prompts(self):
        s = session()
        s.prompt()
        s.call("t", [("Bash", {"command": "ls"}, "out")])
        s.prompt()
        s.call()
        self.assertEqual(2, self.analyse(s)["prompts"])

    def test_bad_lines_are_skipped(self):
        s = session()
        s.prompt()
        s.call()
        path = s.save(self.dir)
        with path.open("a", encoding="utf-8") as f:
            f.write("{not json\n")
        self.assertEqual(1, len(sr.load_session(path).requests))


class CacheTest(Tmp):
    def test_an_idle_gap_longer_than_the_ttl_rewrites_the_prefix(self):
        s = session(base_tokens=150000)
        s.prompt()
        s.call()
        s.prompt(wait=20 * 60)
        s.call()
        rep = self.analyse(s)
        gaps = rep["idle_gaps"]
        self.assertEqual(1, len(gaps))
        self.assertTrue(gaps[0]["cache_missed"])
        self.assertGreater(gaps[0]["minutes"], 19)
        self.assertEqual("5m", rep["ttl"])
        f = [x for x in rep["findings"] if x["kind"] == "cache-expired-after-idle"]
        self.assertEqual(1, len(f))
        self.assertGreater(f[0]["tokens"], 150000)

    def test_short_gaps_and_small_prefixes_are_not_findings(self):
        s = session(base_tokens=150000)
        s.prompt()
        s.call()
        s.prompt(wait=200)
        s.call()
        self.assertEqual([], self.analyse(s)["idle_gaps"])
        small = session("s2", base_tokens=3000)
        small.prompt()
        small.call()
        small.prompt(wait=3600)
        small.call()
        self.assertEqual([], [x for x in self.analyse(small)["findings"] if x["kind"] == "cache-expired-after-idle"])

    def test_a_one_hour_ttl_survives_a_forty_minute_gap(self):
        s = session(base_tokens=150000, ttl="1h")
        s.prompt()
        s.call()
        s.prompt(wait=40 * 60)
        s.call()
        rep = self.analyse(s)
        self.assertEqual("1h", rep["ttl"])
        self.assertEqual([], [x for x in rep["findings"] if x["kind"].startswith("cache")])
        self.assertEqual(1, rep["gaps_survived"])

    def test_compaction_is_an_expected_rebuild_not_a_miss(self):
        s = session(base_tokens=120000)
        s.prompt()
        s.call()
        s.compact(post_tokens=20000, wait=30)
        s.prompt(wait=10)
        s.call()
        rep = self.analyse(s)
        self.assertEqual(1, len(rep["compactions"]))
        self.assertEqual("manual", rep["compactions"][0]["trigger"])
        self.assertEqual([], [x for x in rep["findings"] if x["kind"].startswith("cache")])
        self.assertEqual(1, rep["expected_rebuilds"])

    def test_a_model_switch_is_a_miss_with_its_cause(self):
        s = session(base_tokens=100000)
        s.prompt()
        s.call()
        s.prompt(wait=20)
        s.model = "claude-opus-5-5"
        s.cached = 0  # each model has its own cache
        s.call()
        rep = self.analyse(s)
        misses = [x for x in rep["findings"] if x["kind"] == "cache-miss"]
        self.assertEqual(1, len(misses))
        self.assertIn("model", misses[0]["detail"])


class ToolResultTest(Tmp):
    def test_giant_results_are_listed_by_tool_and_size_without_content(self):
        s = session()
        s.prompt(SECRET)
        s.call("t", [("Bash", {"command": f"cat {SECRET}.log"}, SECRET + "z" * 90000)])
        for _ in range(5):
            s.prompt()
            s.call()
        rep = self.analyse(s)
        top = rep["largest_tool_results"][0]
        self.assertEqual("Bash", top["tool"])
        self.assertGreater(top["chars"], 90000)
        giant = [x for x in rep["findings"] if x["kind"] == "giant-tool-result"]
        self.assertEqual(1, len(giant))
        self.assertEqual(5, giant[0]["evidence"]["requests_after"])
        self.assertNotIn(SECRET, json.dumps(rep))

    def test_small_results_are_not_findings(self):
        s = session()
        s.prompt()
        s.call("t", [("Bash", {"command": "ls"}, "a" * 2000)])
        self.assertEqual([], [x for x in self.analyse(s)["findings"] if x["kind"] == "giant-tool-result"])

    def test_result_content_given_as_a_list_of_blocks_is_measured(self):
        s = session()
        s.prompt()
        s.call("t", [("WebFetch", {"url": "https://example.com"}, "q")])
        s.records[-1]["message"]["content"][0]["content"] = [{"type": "text", "text": "w" * 5000},
                                                              {"type": "image", "source": {}}]
        self.assertEqual(5000, self.analyse(s)["largest_tool_results"][0]["chars"])


class RepeatedReadTest(Tmp):
    def test_a_file_read_nine_times_is_a_finding(self):
        s = session()
        for _ in range(9):
            s.prompt()
            s.call("t", [("Read", {"file_path": f"{CWD}/src/pricing/rules.py"}, "r" * 30000)])
        rep = self.analyse(s)
        reads = rep["repeated_reads"]
        self.assertEqual("src/pricing/rules.py", reads[0]["file"])
        self.assertEqual(9, reads[0]["reads"])
        self.assertEqual(8, reads[0]["redundant"])
        f = [x for x in rep["findings"] if x["kind"] == "repeated-read"]
        self.assertEqual(1, len(f))
        self.assertGreater(f[0]["tokens"], 8 * 8000)

    def test_a_reread_after_an_edit_is_not_redundant(self):
        s = session()
        p = f"{CWD}/app.py"
        s.prompt()
        s.call("t", [("Read", {"file_path": p}, "a" * 9000)])
        s.call("t", [("Edit", {"file_path": p, "old_string": "a", "new_string": "b"}, "ok")])
        s.call("t", [("Read", {"file_path": p}, "a" * 9000)])
        rep = self.analyse(s)
        self.assertEqual(0, rep["repeated_reads"][0]["redundant"])
        self.assertEqual([], [x for x in rep["findings"] if x["kind"] == "repeated-read"])

    def test_reading_a_big_file_in_chunks_is_not_redundant(self):
        s = session()
        p = f"{CWD}/big.py"
        s.prompt()
        for off in (1, 2001, 4001):
            s.call("t", [("Read", {"file_path": p, "offset": off, "limit": 2000}, "c" * 9000)])
        self.assertEqual(0, self.analyse(s)["repeated_reads"][0]["redundant"])

    def test_paths_outside_the_project_are_shortened_and_can_be_hashed(self):
        s = session()
        for _ in range(3):
            s.prompt()
            s.call("t", [("Read", {"file_path": "/home/someone/private/notes-of-someone.txt"}, "n" * 9000)])
        rep = self.analyse(s)
        self.assertNotIn("/home/someone", json.dumps(rep))
        hashed = sr.analyse_session(sr.load_session(self.dir / "s1.jsonl"), sr.Options(hash_paths=True))
        self.assertNotIn("notes-of-someone", json.dumps(hashed))
        self.assertTrue(hashed["repeated_reads"][0]["file"].startswith("file-"))


class SubagentTest(Tmp):
    def test_subagent_tokens_are_counted_apart(self):
        s = session(base_tokens=30000)
        s.prompt()
        s.call()
        sub = s.subagent("Explore", "find the pricing rules")
        for _ in range(4):
            sub.call("t", [("Read", {"file_path": f"{CWD}/x.py"}, "s" * 20000)])
        sub.finish()
        rep = self.analyse(s)
        self.assertEqual(1, rep["subagents"]["count"])
        self.assertEqual({"Explore": 1}, rep["subagents"]["by_type"])
        self.assertGreater(rep["subagents"]["share_of_weighted_tokens"], 0.1)
        self.assertLess(rep["subagents"]["share_of_weighted_tokens"], 1.0)
        # the subagent's reads do not count as repeated reads of the main thread
        self.assertEqual([], rep["repeated_reads"])


class ContextTest(Tmp):
    def test_startup_attachments_are_measured(self):
        s = session()
        s.startup(instructions=[(f"{CWD}/CLAUDE.md", "c" * 7000), ("/home/u/.claude/CLAUDE.md", "u" * 700)],
                  skills=["a", "b", "c"], skill_chars=9000, mcp_instructions={"github": 1200},
                  deferred_tools=["mcp__github__create_issue", "mcp__github__list_prs", "WebFetch"])
        s.prompt()
        s.call()
        st = self.analyse(s)["startup"]
        self.assertEqual({"CLAUDE.md": 7000, "~/.claude/CLAUDE.md": 700},
                         {f["file"]: f["chars"] for f in st["instruction_files"]})
        self.assertEqual(3, st["skills"]["count"])
        self.assertEqual(9000, st["skills"]["chars"])
        self.assertEqual({"github": 1200}, st["mcp_instructions_chars"])
        self.assertEqual({"github": 2}, st["deferred_mcp_tools"])
        self.assertGreater(self.analyse(s)["first_request_context"], 19000)

    def test_a_session_continued_after_compaction_has_no_startup_context(self):
        s = session(base_tokens=900000)
        s.call()              # the request that filled the context of the previous session
        s.compact(trigger="auto", post_tokens=30000, wait=5)
        s.prompt(wait=5)
        s.call()
        rep = self.analyse(s)
        self.assertIsNone(rep["first_request_context"])
        self.assertTrue(rep["continued_after_compaction"])

    def test_a_session_that_stays_large_is_a_finding(self):
        s = session(base_tokens=180000)
        for _ in range(25):
            s.prompt(wait=20)
            s.call()
        f = [x for x in self.analyse(s)["findings"] if x["kind"] == "large-context"]
        self.assertEqual(1, len(f))

    def test_weighted_tokens_use_the_cache_prices(self):
        u = sr.Request(key="r", ts=None, model="claude-sonnet-5", input=1000, cache_read=1000,
                       cache_write=1000, cw_5m=1000, cw_1h=0, output=100)
        self.assertAlmostEqual(1000 + 100 + 1250 + 500, sr.weighted(u))
        u2 = sr.Request(key="r", ts=None, model="claude-opus-5-5", input=0, cache_read=1000, cache_write=1000,
                        cw_5m=0, cw_1h=1000, output=0)
        self.assertAlmostEqual(50 + 2000, sr.weighted(u2))


class CliTest(Tmp):
    def test_encoded_project_dir(self):
        self.assertEqual("C--Users-me-My-Project", sr.encode_project("C:\\Users\\me\\My Project"))
        self.assertEqual("-work-shop", sr.encode_project("/work/shop"))

    def test_cli_writes_markdown_and_json_without_message_text(self):
        for i in range(3):
            s = SessionSynth(f"sess{i}", CWD, utc(2026, 12, 1 + i, 9, 0, 0), base_tokens=50000)
            s.prompt(SECRET)
            s.call(SECRET, [("Bash", {"command": SECRET}, SECRET * 3000)])
            s.prompt(SECRET, wait=30 * 60)
            s.call(SECRET)
            s.save(self.dir)
        md, js = self.dir / "r.md", self.dir / "r.json"
        out = subprocess.run([sys.executable, str(Path(sr.__file__)), str(self.dir), "--md", str(md), "--json",
                              str(js), "--last", "2"], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(0, out.returncode, out.stderr)
        data = json.loads(js.read_text(encoding="utf-8"))
        self.assertEqual(2, len(data["sessions"]))
        self.assertEqual(["sess2", "sess1"], [x["session"] for x in data["sessions"]])
        text = md.read_text(encoding="utf-8")
        self.assertIn("cache-expired-after-idle", text)
        for blob in (text, js.read_text(encoding="utf-8"), out.stdout):
            self.assertNotIn(SECRET, blob)

    def test_a_moved_project_finds_its_transcripts_by_folder_name(self):
        home = self.dir / "home"
        tx = home / ".claude" / "projects" / "-work-shop"
        s = session()
        s.prompt()
        s.call()
        s.save(tx)
        (home / ".claude" / "projects" / "-work-other").mkdir()
        project = self.dir / "copy" / "shop"
        project.mkdir(parents=True)
        out = subprocess.run([sys.executable, str(Path(sr.__file__)), "--project", str(project), "--home", str(home)],
                             capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(0, out.returncode, out.stderr)
        self.assertIn("using -work-shop", out.stderr)
        (home / ".claude" / "projects" / "-old-shop").mkdir()
        out = subprocess.run([sys.executable, str(Path(sr.__file__)), "--project", str(project), "--home", str(home)],
                             capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(2, out.returncode)
        self.assertIn("-old-shop, -work-shop", out.stderr)

    def test_no_transcripts_is_a_clear_error(self):
        out = subprocess.run([sys.executable, str(Path(sr.__file__)), str(self.dir / "none")],
                             capture_output=True, text=True)
        self.assertEqual(2, out.returncode)
        self.assertIn("no transcripts", out.stderr)


if __name__ == "__main__":
    unittest.main()
