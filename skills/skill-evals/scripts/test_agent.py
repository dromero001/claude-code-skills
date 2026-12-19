import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import agent


def cli_output(**over):
    data = {"type": "result", "subtype": "success", "is_error": False, "duration_ms": 12500, "num_turns": 7,
            "total_cost_usd": 0.0712, "result": "done",
            "usage": {"input_tokens": 10, "output_tokens": 900, "cache_read_input_tokens": 20000,
                      "cache_creation_input_tokens": 5000},
            "modelUsage": {"claude-sonnet-x": {"inputTokens": 10, "outputTokens": 900, "cacheReadInputTokens": 20000,
                                               "cacheCreationInputTokens": 5000},
                           "claude-haiku-x": {"inputTokens": 5, "outputTokens": 100}},
            "permission_denials": [],
            "subagent_stats": {"spawned": 2},
            "structured_output": {"findings": [{"file": "a.py", "summary": "bad"}], "verdict": "NOT YET"}}
    data.update(over)
    return json.dumps(data)


class ParseResultTest(unittest.TestCase):
    def test_structured_output_cost_tokens_and_time(self):
        out = agent.parse_result(cli_output())
        self.assertTrue(out.ok)
        self.assertEqual([{"file": "a.py", "summary": "bad"}], out.findings)
        self.assertEqual("NOT YET", out.verdict)
        self.assertEqual((0.0712, 12.5, 7, 2), (out.cost_usd, out.duration_s, out.num_turns, out.subagents))
        self.assertEqual(26015, sum(out.tokens.values()))  # every model of the run, subagents included
        self.assertEqual(["claude-haiku-x", "claude-sonnet-x"], out.models)
        self.assertEqual(12.5, out.duration_s)

    def test_tokens_fall_back_to_the_session_usage(self):
        self.assertEqual(25910, sum(agent.parse_result(cli_output(modelUsage={})).tokens.values()))

    def test_falls_back_to_the_last_json_block_in_the_text(self):
        text = 'Report:\n```json\n{"findings": [{"file": "b.py", "summary": "x"}], "verdict": "OK"}\n```'
        out = agent.parse_result(cli_output(structured_output=None, result=text))
        self.assertTrue(out.ok)
        self.assertEqual("b.py", out.findings[0]["file"])

    def test_errors_and_denials_are_recorded(self):
        out = agent.parse_result(cli_output(is_error=True, subtype="error_max_budget_usd", structured_output=None,
                                            permission_denials=[{"tool_name": "Bash", "tool_input": {"command": "rm -rf x"}}]))
        self.assertFalse(out.ok)
        self.assertEqual("error_max_budget_usd", out.error)
        self.assertEqual(["Bash: rm -rf x"], out.denied)
        self.assertFalse(agent.parse_result("not json").ok)

    def test_round_trip_through_a_dict(self):
        out = agent.parse_result(cli_output())
        self.assertEqual(out, agent.RunOutput.from_dict(json.loads(json.dumps(out.to_dict()))))


class BuildCommandTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.skill = self.tmp / "skills" / "demo"
        (self.skill / "scripts").mkdir(parents=True)
        (self.skill / "SKILL.md").write_text("---\nname: demo\ndescription: d\n---\n# Demo\nDo X.\n", encoding="utf-8")
        self.agent_md = self.tmp / "agents" / "refuter.md"
        self.agent_md.parent.mkdir()
        self.agent_md.write_text("---\nname: refuter\ndescription: tries to disprove\ntools: Read, Grep\n---\n"
                                 "You disprove findings.\n", encoding="utf-8")
        patcher = mock.patch.object(agent, "claude_executable", return_value="claude")
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_baseline_has_no_skill_and_no_extra_permissions(self):
        cmd = agent.build_command(agent.RunSpec("baseline"), "Review.", self.tmp, "sonnet")
        self.assertEqual(["claude", "-p"], cmd[:2])
        for flag in ("--no-session-persistence", "--strict-mcp-config", "--disable-slash-commands"):
            self.assertIn(flag, cmd)
        self.assertEqual("project", cmd[cmd.index("--setting-sources") + 1])
        self.assertEqual("none", cmd[cmd.index("--permission-prompts") + 1])
        self.assertNotIn("--append-system-prompt-file", cmd)
        self.assertNotIn("--allowedTools", cmd)
        self.assertTrue(cmd[2].startswith("Review.") and "structured output" in cmd[2])

    def test_skill_is_injected_for_this_run_only(self):
        spec = agent.RunSpec.from_condition("with-skill", {"skills": ["skills/demo"], "agents": ["agents/refuter.md"]},
                                            self.tmp)
        cmd = agent.build_command(spec, "Review.", self.tmp, "sonnet", effort="low", max_budget_usd=1.5)
        appended = Path(cmd[cmd.index("--append-system-prompt-file") + 1]).read_text(encoding="utf-8")
        self.assertIn("# Demo\nDo X.", appended)
        self.assertIn(f"python {self.skill.resolve().as_posix()}/scripts/", appended)
        self.assertIn(str(self.skill.resolve()), cmd)
        self.assertEqual(f"Bash(python {self.skill.resolve().as_posix()}/scripts/*)",
                         cmd[cmd.index("--allowedTools") + 1])
        agents = json.loads(Path(cmd[cmd.index("--agents") + 1]).read_text(encoding="utf-8"))
        self.assertEqual({"refuter": {"description": "tries to disprove", "prompt": "You disprove findings.",
                                      "tools": ["Read", "Grep"]}}, agents)
        self.assertEqual(("low", "1.5"), (cmd[cmd.index("--effort") + 1], cmd[cmd.index("--max-budget-usd") + 1]))

    def test_skill_override_replaces_the_first_skill(self):
        other = self.tmp / "copy"
        other.mkdir()
        (other / "SKILL.md").write_text("---\nname: demo\n---\nEdited.\n", encoding="utf-8")
        spec = agent.RunSpec.from_condition("with-skill", {"skill": "skills/demo"}, self.tmp, skill_override=other)
        self.assertEqual([other], spec.skills)
        self.assertEqual([], agent.RunSpec.from_condition("baseline", {}, self.tmp, skill_override=other).skills)

    def test_missing_skill_is_an_error(self):
        with self.assertRaises(FileNotFoundError):
            agent.RunSpec.from_condition("x", {"skills": ["skills/none"]}, self.tmp)


class EnvTest(unittest.TestCase):
    def test_nested_session_variables_are_removed(self):
        env = {"PATH": "p", "CLAUDECODE": "1", "CLAUDE_CODE_SESSION_ID": "s", "CLAUDE_CODE_GIT_BASH_PATH": "g"}
        with mock.patch.dict(agent.os.environ, env, clear=True):
            self.assertEqual({"PATH": "p", "CLAUDE_CODE_GIT_BASH_PATH": "g"}, agent.child_env())


if __name__ == "__main__":
    unittest.main()
