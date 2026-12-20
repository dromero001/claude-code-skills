"""Running Claude Code headless for one eval case, and parsing what comes back.

Every run is isolated: a fresh temporary workspace holding only the fixture, no user or local settings
(so no hooks, plugins or permission rules of the machine), no MCP servers but the ones a condition attaches,
no installed skills, and no session saved. The skill under test is injected for that one invocation only (its SKILL.md appended to the
system prompt, its folder added read-only); nothing is installed. Commands that change files are denied
without a prompt; the only commands pre-approved are the skill's own scripts and any the condition lists.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path

FINDINGS_SCHEMA = {
    "type": "object",
    "properties": {
        "findings": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "file": {"type": "string", "description": "path relative to the project root, '' if project-wide"},
                    "line": {"type": ["integer", "null"]},
                    "category": {"type": "string"},
                    "severity": {"type": "string", "enum": ["high", "medium", "low"]},
                    "summary": {"type": "string", "description": "the problem in one or two sentences"},
                    "evidence": {"type": "string", "description": "the code, import or command output that shows it"},
                    "confidence": {"type": "string"},
                },
                "required": ["file", "summary"],
            },
        },
        "verdict": {"type": "string"},
        "notes": {"type": "string"},
    },
    "required": ["findings", "verdict"],
}

OUTPUT_CONTRACT = (
    "\n\nWhen you have finished, return the result as structured output: one entry in `findings` for each "
    "distinct problem you would ask to fix (file relative to the project root, line if you know it, a short "
    "category, severity, a one- or two-sentence summary and the evidence), and a one-line `verdict`. "
    "Report only problems you are confident about; do not list suggestions, praise or optional improvements "
    "as findings. You cannot modify files."
)

DEFAULT_TOOLS = "Read,Grep,Glob,Bash"

# Variables that make a child think it runs inside another Claude Code session.
_KEEP = {"CLAUDE_CODE_GIT_BASH_PATH", "CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX",
         "CLAUDE_CODE_OAUTH_TOKEN", "CLAUDE_CODE_MAX_OUTPUT_TOKENS"}


def child_env() -> dict[str, str]:
    env = {}
    for k, v in os.environ.items():
        if k in ("CLAUDECODE", "CLAUDE_PID", "CLAUDE_EFFORT"):
            continue
        if k.startswith("CLAUDE_CODE_") and k not in _KEEP:
            continue
        env[k] = v
    return env


def claude_executable() -> str:
    exe = shutil.which("claude")
    if not exe:
        raise RuntimeError("the Claude Code CLI ('claude') is not on PATH")
    return exe


@dataclass
class RunSpec:
    """What one condition gives the agent."""
    name: str
    skills: list[Path] = field(default_factory=list)
    agents: list[Path] = field(default_factory=list)
    system_append: list[Path] = field(default_factory=list)
    tools: str = DEFAULT_TOOLS
    allowed_tools: list[str] = field(default_factory=list)
    prompt_suffix: str = ""
    model: str | None = None
    mcp_configs: list[Path] = field(default_factory=list)

    @staticmethod
    def from_condition(name: str, cond: dict, root: Path, skill_override: Path | None = None) -> "RunSpec":
        skills = [root / s for s in (cond.get("skills") or ([cond["skill"]] if cond.get("skill") else []))]
        if skill_override is not None and skills:
            skills[0] = skill_override  # tune.py: the first skill of a condition is the one under test
        for s in skills:
            if not (s / "SKILL.md").is_file():
                raise FileNotFoundError(f"condition {name!r}: no SKILL.md in {s}")
        raw_mcp = cond.get("mcp_config") or []
        mcp_configs = [root / m for m in ([raw_mcp] if isinstance(raw_mcp, str) else raw_mcp)]
        for m in mcp_configs:
            if not m.is_file():
                raise FileNotFoundError(f"condition {name!r}: MCP configuration not found: {m}")
        return RunSpec(name=name, skills=skills, agents=[root / a for a in cond.get("agents", [])],
                       system_append=[root / f for f in cond.get("system_append", [])],
                       tools=cond.get("tools", DEFAULT_TOOLS), allowed_tools=list(cond.get("allowed_tools", [])),
                       prompt_suffix=cond.get("prompt_suffix", ""), model=cond.get("model"),
                       mcp_configs=mcp_configs)


def parse_frontmatter(text: str) -> tuple[dict, str]:
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", text, re.S)
    if not m:
        return {}, text
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line and not line.startswith((" ", "\t")):
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    return meta, m.group(2)


def agents_json(paths: list[Path]) -> dict:
    """Subagent definitions (`--agents`) from agent Markdown files with frontmatter."""
    out = {}
    for p in paths:
        meta, body = parse_frontmatter(p.read_text(encoding="utf-8"))
        name = meta.get("name") or p.stem
        entry = {"description": meta.get("description", ""), "prompt": body.strip()}
        if meta.get("tools"):
            entry["tools"] = [t.strip() for t in meta["tools"].split(",") if t.strip()]
        if meta.get("model"):
            entry["model"] = meta["model"]
        out[name] = entry
    return out


def skill_preamble(skill_dir: Path) -> str:
    text = (skill_dir / "SKILL.md").read_text(encoding="utf-8")
    meta, _ = parse_frontmatter(text)
    d = skill_dir.resolve().as_posix()
    return (f"# Skill loaded for this task: {meta.get('name', skill_dir.name)}\n\n"
            f"The skill below is loaded for this task; apply it. Its supporting files (scripts, examples) are "
            f"in `{d}`. Run its scripts exactly as `python {d}/scripts/<script>.py <arguments>`.\n\n"
            f"<skill>\n{text}\n</skill>\n")


def build_command(spec: RunSpec, prompt: str, scratch: Path, model: str, effort: str | None = None,
                  max_budget_usd: float | None = None, schema: dict = FINDINGS_SCHEMA,
                  contract: str = OUTPUT_CONTRACT) -> list[str]:
    """The `claude -p` command for one run; files it needs (system prompt, agents) go into `scratch`. A set
    that asks for something other than findings passes its own `schema` and `contract` (the closing
    instruction). `--verbose` makes the CLI print the whole transcript, so tool calls can be counted."""
    cmd = [claude_executable(), "-p", prompt + spec.prompt_suffix + contract,
           "--output-format", "json", "--verbose", "--no-session-persistence",
           "--setting-sources", "project", "--strict-mcp-config", "--disable-slash-commands",
           "--permission-mode", "default", "--permission-prompts", "none",
           "--tools", spec.tools, "--json-schema", json.dumps(schema), "--model", spec.model or model]
    allowed = list(spec.allowed_tools)
    appended = []
    for s in spec.skills:
        appended.append(skill_preamble(s))
        cmd += ["--add-dir", str(s.resolve())]
        if (s / "scripts").is_dir():
            allowed.append(f"Bash(python {s.resolve().as_posix()}/scripts/*)")
    for f in spec.system_append:
        appended.append(f.read_text(encoding="utf-8"))
    if appended:
        sp = scratch / "append-system-prompt.md"
        sp.write_text("\n\n".join(appended), encoding="utf-8")
        cmd += ["--append-system-prompt-file", str(sp)]
    if spec.mcp_configs:
        # Only the condition's own servers: --strict-mcp-config above still ignores every other source.
        cmd += ["--mcp-config", *(str(m.resolve()) for m in spec.mcp_configs)]
    if spec.agents:
        af = scratch / "agents.json"
        af.write_text(json.dumps(agents_json(spec.agents), indent=1), encoding="utf-8")
        cmd += ["--agents", str(af)]
    if allowed:
        cmd += ["--allowedTools", *allowed]
    if effort:
        cmd += ["--effort", effort]
    if max_budget_usd:
        cmd += ["--max-budget-usd", str(max_budget_usd)]
    return cmd


@dataclass
class RunOutput:
    ok: bool
    findings: list[dict]
    verdict: str = ""
    error: str = ""
    cost_usd: float | None = None
    duration_s: float | None = None   # as reported by the CLI
    wall_s: float | None = None       # measured around the process
    tokens: dict = field(default_factory=dict)
    num_turns: int | None = None
    subagents: int | None = None
    permission_denials: int = 0
    denied: list[str] = field(default_factory=list)
    models: list[str] = field(default_factory=list)
    result_text: str = ""
    payload: dict | None = None       # the structured output as returned, whatever its schema
    tool_calls: dict = field(default_factory=dict)   # tool name -> calls (from a verbose transcript)
    tool_log: list[str] = field(default_factory=list)  # each call: tool name and its main input, shortened

    def to_dict(self) -> dict:
        return self.__dict__.copy()

    @staticmethod
    def from_dict(d: dict) -> "RunOutput":
        return RunOutput(**{k: d[k] for k in RunOutput.__dataclass_fields__ if k in d})


def _last_json_object(text: str) -> dict | None:
    """The last JSON object with a `findings` key in free text (fenced or not)."""
    for m in reversed(list(re.finditer(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S))):
        try:
            obj = json.loads(m.group(1))
            if isinstance(obj, dict) and "findings" in obj:
                return obj
        except json.JSONDecodeError:
            pass
    start = text.rfind('{"findings"')
    if start >= 0:
        try:
            obj, _ = json.JSONDecoder().raw_decode(text[start:])
            return obj
        except json.JSONDecodeError:
            return None
    return None


# The answer itself goes through this tool; it is not a call the agent made to do the work.
_ANSWER_TOOL = "StructuredOutput"


def _tool_input_text(inp) -> str:
    if isinstance(inp, dict):
        for key in ("command", "sql", "file_path", "pattern", "table", "query"):
            if isinstance(inp.get(key), str):
                return inp[key]
    return json.dumps(inp, ensure_ascii=False)


def _tool_calls(transcript: list) -> tuple[dict, list[str]]:
    counts: dict[str, int] = {}
    log: list[str] = []
    for message in transcript:
        if not isinstance(message, dict) or message.get("type") != "assistant":
            continue
        for block in (message.get("message") or {}).get("content") or []:
            if not isinstance(block, dict) or block.get("type") != "tool_use" or block.get("name") == _ANSWER_TOOL:
                continue
            name = str(block.get("name"))
            counts[name] = counts.get(name, 0) + 1
            log.append(f"{name}: {_tool_input_text(block.get('input'))[:300]}")
    return counts, log


def parse_result(stdout: str, wall_s: float | None = None) -> RunOutput:
    try:
        data = json.loads(stdout)
    except json.JSONDecodeError:
        return RunOutput(ok=False, findings=[], error="output is not JSON: " + stdout[:300], duration_s=wall_s)
    tool_calls, tool_log = {}, []
    if isinstance(data, list):  # --verbose: the whole transcript, the result last
        tool_calls, tool_log = _tool_calls(data)
        results = [m for m in data if isinstance(m, dict) and m.get("type") == "result"]
        if not results:
            return RunOutput(ok=False, findings=[], error="no result in the transcript", duration_s=wall_s,
                             tool_calls=tool_calls, tool_log=tool_log)
        data = results[-1]
    # `modelUsage` (like `total_cost_usd`) covers the whole run, subagents included; the top-level `usage` covers
    # only the main session's last turn, so it is a fallback.
    model_usage = data.get("modelUsage") or {}
    if model_usage:
        tokens = {"input": sum(m.get("inputTokens", 0) for m in model_usage.values()),
                  "output": sum(m.get("outputTokens", 0) for m in model_usage.values()),
                  "cache_read": sum(m.get("cacheReadInputTokens", 0) for m in model_usage.values()),
                  "cache_creation": sum(m.get("cacheCreationInputTokens", 0) for m in model_usage.values())}
    else:
        usage = data.get("usage") or {}
        tokens = {"input": usage.get("input_tokens", 0), "output": usage.get("output_tokens", 0),
                  "cache_read": usage.get("cache_read_input_tokens", 0),
                  "cache_creation": usage.get("cache_creation_input_tokens", 0)}
    common = dict(cost_usd=data.get("total_cost_usd"), wall_s=wall_s,
                  duration_s=(data["duration_ms"] / 1000) if data.get("duration_ms") else wall_s,
                  tokens=tokens, num_turns=data.get("num_turns"),
                  subagents=(data.get("subagent_stats") or {}).get("spawned"),
                  permission_denials=len(data.get("permission_denials") or []),
                  denied=[f"{d.get('tool_name')}: {str((d.get('tool_input') or {}).get('command') or d.get('tool_input'))[:160]}"
                          for d in data.get("permission_denials") or []],
                  models=sorted((data.get("modelUsage") or {}).keys()), result_text=data.get("result") or "",
                  tool_calls=tool_calls, tool_log=tool_log)
    payload = data.get("structured_output")
    if not isinstance(payload, dict):
        payload = _last_json_object(data.get("result") or "")
    if data.get("is_error") or not isinstance(payload, dict):
        reason = data.get("subtype") or "no structured output"
        return RunOutput(ok=False, findings=[], error=str(reason), **common)
    findings = [f for f in payload.get("findings") or [] if isinstance(f, dict)]
    return RunOutput(ok=True, findings=findings, verdict=str(payload.get("verdict") or ""), payload=payload,
                     **common)


def run(cmd: list[str], cwd: Path, timeout_s: int) -> RunOutput:
    t0 = time.monotonic()
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           stdin=subprocess.DEVNULL, env=child_env(), timeout=timeout_s)
    except subprocess.TimeoutExpired:
        return RunOutput(ok=False, findings=[], error=f"timeout after {timeout_s}s", duration_s=timeout_s)
    wall = time.monotonic() - t0
    out = parse_result(p.stdout, wall)
    if not out.ok and p.returncode != 0 and p.stderr.strip():
        out.error += " | " + p.stderr.strip()[:300]
    return out


def ask_json(prompt: str, schema: dict, model: str, cwd: Path, timeout_s: int = 300,
             system_prompt: str | None = None) -> tuple[dict | None, dict]:
    """A tool-less, one-shot structured answer (used by the judge and the tuner). Returns (answer, usage)."""
    cmd = [claude_executable(), "-p", prompt, "--output-format", "json", "--no-session-persistence",
           "--setting-sources", "project", "--strict-mcp-config", "--disable-slash-commands",
           "--tools", "", "--json-schema", json.dumps(schema), "--model", model]
    if system_prompt:
        cmd += ["--append-system-prompt", system_prompt]
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           stdin=subprocess.DEVNULL, env=child_env(), timeout=timeout_s)
        data = json.loads(p.stdout)
    except (subprocess.TimeoutExpired, json.JSONDecodeError):
        return None, {}
    usage = {"cost_usd": data.get("total_cost_usd"), "duration_s": (data.get("duration_ms") or 0) / 1000}
    answer = data.get("structured_output")
    return (answer if isinstance(answer, dict) else None), usage
