import io
import json
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

import always_loaded as al
from synth import SessionSynth, utc

FAKE_SERVER = textwrap.dedent('''
    import json, sys
    TOOLS = [{"name": f"tool_{i}", "description": "Does thing %d. " % i * 70,
              "inputSchema": {"type": "object", "properties": {"q": {"type": "string"}}}} for i in range(40)]
    for line in sys.stdin:
        msg = json.loads(line)
        if msg.get("method") == "initialize":
            out = {"jsonrpc": "2.0", "id": msg["id"], "result": {"protocolVersion": "2025-06-18",
                   "capabilities": {"tools": {}}, "serverInfo": {"name": "fake", "version": "1"}}}
        elif msg.get("method") == "tools/list":
            cur = int((msg.get("params") or {}).get("cursor") or 0)
            page = TOOLS[cur:cur + 25]
            res = {"tools": page}
            if cur + 25 < len(TOOLS):
                res["nextCursor"] = str(cur + 25)
            out = {"jsonrpc": "2.0", "id": msg["id"], "result": res}
        else:
            continue
        print(json.dumps(out), flush=True)
''')


class Fixture(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        root = Path(self._td.name)
        self.project = root / "work" / "shop"
        self.home = root / "home"
        self.tx = self.home / ".claude" / "projects" / "-work-shop"
        for d in (self.project, self.home / ".claude", self.tx / "memory"):
            d.mkdir(parents=True)

    def tearDown(self):
        self._td.cleanup()

    def write(self, path: Path, text: str) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def sessions(self, n=3, mcp_tools=()):
        for i in range(n):
            s = SessionSynth(f"s{i}", str(self.project), utc(2026, 12, 1 + i, 9))
            s.startup(skills=["a", "b"], skill_chars=4200, mcp_instructions={"github": 700},
                      deferred_tools=["mcp__github__list_prs", "mcp__github__create_issue"])
            s.prompt()
            s.call("t", [(name, {}, "ok") for name in mcp_tools])
            s.save(self.tx)

    def run_it(self, **kw) -> dict:
        ctx = al.analyse(self.project, self.home, self.tx, **kw)
        return al.to_report(ctx)

    def kinds(self, rep):
        return [f["kind"] for f in rep["findings"]]


class InstructionTest(Fixture):
    def test_project_user_ancestor_local_and_rules_are_found_in_load_order(self):
        self.write(self.home / ".claude" / "CLAUDE.md", "user prefs\n")
        self.write(self.project.parent / "CLAUDE.md", "parent\n")
        self.write(self.project / "CLAUDE.md", "project\n")
        self.write(self.project / "CLAUDE.local.md", "mine\n")
        self.write(self.project / ".claude" / "rules" / "style.md", "always\n")
        self.write(self.project / ".claude" / "rules" / "api.md", "---\npaths: src/api/**\n---\nonly api\n")
        self.write(self.project / "sub" / "CLAUDE.md", "on demand\n")
        names = [p.as_posix().split("/")[-2:] for p in al.instruction_files(
            al.Ctx(self.project, self.home, None, None))]
        self.assertEqual([[".claude", "CLAUDE.md"], ["work", "CLAUDE.md"], ["shop", "CLAUDE.md"],
                          ["shop", "CLAUDE.local.md"], ["rules", "style.md"]], names)

    def test_agents_md_counts_only_without_a_claude_md(self):
        self.write(self.project / "AGENTS.md", "agents\n")
        self.assertEqual(["AGENTS.md"], [p.name for p in al.instruction_files(
            al.Ctx(self.project, self.home, None, None))])
        self.write(self.project / "CLAUDE.md", "claude\n")
        self.assertEqual(["CLAUDE.md"], [p.name for p in al.instruction_files(
            al.Ctx(self.project, self.home, None, None))])

    def test_imports_are_loaded_with_the_file_up_to_four_hops_and_not_from_code(self):
        self.write(self.project / "CLAUDE.md", "See @docs/a.md and `@docs/ignored.md`.\n")
        self.write(self.project / "docs" / "ignored.md", "I" * 5000)
        prev = "docs/a.md"
        for i in range(6):
            nxt = f"h{i}.md"
            self.write(self.project / prev, f"hop {i} @{nxt}\n" + "x" * 100)
            prev = "docs/" + nxt
        text, files = al.expand_imports(self.project / "CLAUDE.md", self.home)
        self.assertNotIn("I" * 100, text)
        self.assertEqual(4, len(files))

    def test_a_3000_line_claude_md_is_a_high_finding(self):
        self.write(self.project / "CLAUDE.md", "\n".join(f"- rule {i}: do the thing in a careful way" for i in range(3000)))
        rep = self.run_it()
        f = [x for x in rep["findings"] if x["kind"] == "instruction-file-large"][0]
        self.assertEqual("high", f["severity"])
        self.assertEqual("CLAUDE.md", f["source"])
        self.assertGreater(f["tokens"], 30000)

    def test_a_short_claude_md_is_no_finding(self):
        self.write(self.project / "CLAUDE.md", "# Shop\n\n- run tests with `make test`\n")
        self.assertEqual([], self.run_it()["findings"])

    def test_a_time_stamp_line_and_a_hook_that_rewrites_claude_md_are_flagged(self):
        self.write(self.project / "CLAUDE.md", "# Shop\nLast session started: 2026-12-18 09:14:07\n- rule\n")
        self.write(self.project / ".claude" / "settings.json", json.dumps({"hooks": {"SessionStart": [
            {"hooks": [{"type": "command", "command": "python scripts/stamp.py >> CLAUDE.md"}]}]}}))
        rep = self.run_it()
        vol = [x for x in rep["findings"] if x["kind"] == "volatile-always-loaded"]
        self.assertEqual(2, len(vol))
        self.assertTrue(all(x["severity"] == "low" for x in vol))
        self.assertIn("SessionStart", [i["name"] for i in rep["items"] if i["category"] == "hooks"])

    def test_dates_without_a_time_are_not_volatile(self):
        self.write(self.project / "CLAUDE.md", "# Shop\n- decided 2026-12-18: use Postgres\n")
        self.assertEqual([], self.run_it()["findings"])


class MemoryTest(Fixture):
    def test_memory_index_beyond_200_lines_is_cut_and_flagged(self):
        self.write(self.tx / "memory" / "MEMORY.md", "\n".join(f"- [topic {i}](t{i}.md) - a note" for i in range(260)))
        self.write(self.tx / "memory" / "t1.md", "topic")
        rep = self.run_it()
        item = [i for i in rep["items"] if i["category"] == "memory"][0]
        self.assertIn("260 lines", item["note"])
        self.assertIn("1 topic file", item["note"])
        f = [x for x in rep["findings"] if x["kind"] == "memory-index-large"][0]
        self.assertEqual("medium", f["severity"])

    def test_a_short_memory_index_is_fine(self):
        self.write(self.tx / "memory" / "MEMORY.md", "- [a](a.md) - note\n")
        self.assertEqual([], self.run_it()["findings"])


class SkillTest(Fixture):
    def test_skill_descriptions_are_measured_and_long_ones_flagged(self):
        self.write(self.home / ".claude" / "skills" / "deploy" / "SKILL.md",
                   "---\nname: deploy\ndescription: Deploy the app.\n---\nbody " + "b" * 9000)
        self.write(self.project / ".claude" / "skills" / "huge" / "SKILL.md",
                   "---\nname: huge\ndescription: " + "d" * 1500 + "\n---\nbody")
        self.write(self.home / ".claude" / "skills" / ".trash" / "old" / "SKILL.md", "---\nname: old\n---\n")
        rep = self.run_it()
        skills = {i["name"]: i for i in rep["items"] if i["category"] == "skills"}
        self.assertEqual({"deploy", "huge"}, set(skills))
        self.assertLess(skills["deploy"]["tokens"], 20)   # the body is not counted
        self.assertIn("skill-description-long", self.kinds(rep))

    def test_the_measured_listing_from_the_latest_transcript_is_used(self):
        self.sessions(1)
        rep = self.run_it()
        self.assertEqual(al.est(4200), rep["tokens_by_category"]["skills"])


class McpTest(Fixture):
    def mcp(self, servers: dict):
        self.write(self.project / ".mcp.json", json.dumps({"mcpServers": servers}))

    def test_an_unused_deferred_server_is_a_low_finding(self):
        self.mcp({"github": {"command": "gh-mcp"}, "inventory": {"command": "inv"}})
        self.sessions(3, mcp_tools=["mcp__github__list_prs"])
        rep = self.run_it()
        unused = [f for f in rep["findings"] if f["kind"] == "mcp-unused"]
        self.assertEqual(["inventory"], [f["server"] for f in unused])
        self.assertEqual("low", unused[0]["severity"])
        gh = [s for s in rep["mcp_servers"] if s["name"] == "github"][0]
        self.assertEqual(3, gh["sessions_using"])
        self.assertEqual(2, gh["tools"])
        self.assertTrue(gh["mode"].startswith("deferred"))

    def test_an_unused_always_loaded_server_with_40_tools_is_high_when_probed(self):
        server = self.write(self.project / "tools" / "inventory_server.py", FAKE_SERVER)
        self.assertTrue(server.is_file())
        # a relative path: Claude Code starts stdio servers in the project folder, and so does the probe
        self.mcp({"inventory": {"command": sys.executable, "args": ["tools/inventory_server.py"], "alwaysLoad": True}})
        self.sessions(3)
        rep = self.run_it(probe_mcp=True)
        inv = rep["mcp_servers"][0]
        self.assertEqual(40, inv["tools"])
        self.assertGreater(inv["tokens"], 5000)
        f = [x for x in rep["findings"] if x["kind"] == "mcp-unused"][0]
        self.assertEqual("high", f["severity"])

    def test_without_probing_the_size_of_upfront_tools_is_unknown_not_invented(self):
        self.mcp({"inventory": {"command": "inv", "alwaysLoad": True}})
        self.sessions(3)
        rep = self.run_it()
        f = [x for x in rep["findings"] if x["kind"] == "mcp-unused"][0]
        self.assertIn("unknown size", f["detail"])
        self.assertIsNone(rep["mcp_servers"][0]["tokens"])

    def test_tool_search_off_and_disabled_servers(self):
        self.mcp({"a": {"command": "a"}, "b": {"command": "b"}})
        self.write(self.project / ".claude" / "settings.json",
                   json.dumps({"env": {"ENABLE_TOOL_SEARCH": "false"}, "disabledMcpjsonServers": ["b"]}))
        self.sessions(3, mcp_tools=["mcp__a__x"])
        rep = self.run_it()
        self.assertIn("tool-search-off", self.kinds(rep))
        modes = {s["name"]: s["mode"] for s in rep["mcp_servers"]}
        self.assertEqual("disabled", modes["b"])
        self.assertIn("upfront", modes["a"])

    def test_fewer_than_three_sessions_is_not_enough_to_call_a_server_unused(self):
        self.mcp({"inventory": {"command": "inv"}})
        self.sessions(2)
        self.assertNotIn("mcp-unused", self.kinds(self.run_it()))

    def test_servers_seen_only_in_transcripts_are_listed_as_connectors(self):
        self.sessions(3)
        rep = self.run_it()
        item = [i for i in rep["items"] if i["category"] == "mcp"][0]
        self.assertEqual("github", item["name"])
        self.assertIn("connector or plugin", item["source"])
        self.assertIn("used in 0 of 3", item["note"])

    def test_a_copied_project_uses_the_transcripts_named_after_its_folder(self):
        self.sessions(3)
        ctx = al.analyse(self.project, self.home)
        self.assertEqual(self.tx, ctx.transcripts)
        self.assertEqual(3, ctx.sessions_read)

    def test_local_scope_servers_from_claude_json(self):
        self.write(self.home / ".claude.json", json.dumps({"projects": {
            str(self.project.resolve()).replace("\\", "/"): {"mcpServers": {"db": {"command": "db"}}}}}))
        self.assertEqual(["db"], [s["name"] for s in self.run_it()["mcp_servers"]])


class CountTokensTest(Fixture):
    def test_the_api_count_subtracts_the_empty_message_baseline(self):
        self.write(self.project / "CLAUDE.md", "hello world " * 100)
        calls = []

        class Resp(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        def fake_urlopen(req, timeout=30):
            body = json.loads(req.data)
            calls.append(req.headers)
            n = 8 if body["messages"][0]["content"] == "." else 8 + len(body["messages"][0]["content"]) // 6
            return Resp(json.dumps({"input_tokens": n}).encode())

        ctx = al.analyse(self.project, self.home, self.tx)
        al.count_with_api(ctx, "claude-opus-5-5", "k", fake_urlopen)
        item = [i for i in ctx.items if i.category == "instructions"][0]
        self.assertEqual(1200 // 6, item.tokens)
        self.assertTrue(item.measured)
        self.assertEqual("k", calls[0]["X-api-key"])


class CliTest(Fixture):
    def test_cli_prints_markdown_and_writes_json(self):
        self.write(self.project / "CLAUDE.md", "# Shop\n")
        out = subprocess.run([sys.executable, str(Path(al.__file__)), "--project", str(self.project), "--home",
                              str(self.home), "--transcripts", str(self.tx), "--json", str(self.tx / "r.json")],
                             capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(0, out.returncode, out.stderr)
        self.assertIn("# Always loaded", out.stdout)
        self.assertEqual("CLAUDE.md", json.loads((self.tx / "r.json").read_text(encoding="utf-8"))["items"][0]["source"])

    def test_count_tokens_without_a_key_falls_back(self):
        env = {k: v for k, v in __import__("os").environ.items() if k != "ANTHROPIC_API_KEY"}
        out = subprocess.run([sys.executable, str(Path(al.__file__)), "--project", str(self.project), "--home",
                              str(self.home), "--count-tokens"], capture_output=True, text=True, env=env)
        self.assertEqual(0, out.returncode)
        self.assertIn("offline estimate", out.stderr)


if __name__ == "__main__":
    unittest.main()
