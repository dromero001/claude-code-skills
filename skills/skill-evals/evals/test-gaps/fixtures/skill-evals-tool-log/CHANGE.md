# Change: a condition can attach an MCP server; runs record tool calls

(A real commit of this repository's `skill-evals` harness, f16cf2d, reduced to its two Python files.)

- `"mcp_config"` on a condition (one path or a list of paths) is passed as `--mcp-config`; `--strict-mcp-config`
  still keeps out every server of the machine, and `"tools": ""` leaves the agent with the server's tools only.
  A configuration file that does not exist is an error.
- The CLI runs with `--verbose`: the transcript gives the tool calls of each run - `tool_calls` (calls per tool)
  and `tool_log` (each call: the tool name and its main input - the command, SQL, file path, pattern, table or
  query, or else the whole input as JSON - shortened to 300 characters). The answer tool (`StructuredOutput`) is
  not counted. A transcript without a result is a failed run.
- The structured output is kept as returned (`payload`), and `build_command` takes a set's own schema and closing
  contract, so a set can ask for answers instead of findings.

Files: `agent.py`, `test_agent.py`.
