"""Synthetic Claude Code session transcripts, for the tests and the eval fixtures.

The records follow the JSON Lines format Claude Code writes under ~/.claude/projects/<project>/<session>.jsonl:
one record per line; an API response is split over several `assistant` records (one per content block) that
share a `requestId` and repeat the same `usage`; tool results come back in `user` records; subagents write
their own transcripts to <session>/subagents/agent-<id>.jsonl with a .meta.json beside it; compaction leaves a
`system` record with subtype `compact_boundary`. Everything written here is made up.

The cache is simulated the way the API behaves: a request reads the previous request's prefix when it starts
within the TTL of the previous request, and writes whatever is new; after a longer gap it writes everything.
"""

from __future__ import annotations

import json
import uuid as _uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

CHARS_PER_TOKEN = 3.5


def tok(text: str) -> int:
    return int(len(text) / CHARS_PER_TOKEN) + 1


def iso(t: datetime) -> str:
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.") + f"{t.microsecond // 1000:03d}Z"


class SessionSynth:
    def __init__(self, session_id: str, cwd: str, start: datetime, model: str = "claude-sonnet-5-5",
                 ttl: str = "5m", base_tokens: int = 20000, sidechain: bool = False, agent_id: str | None = None):
        self.session_id = session_id
        self.cwd = cwd
        self.t = start
        self.model = model
        self.ttl = ttl
        self.ttl_s = 3600 if ttl == "1h" else 300
        self.context = base_tokens            # system prompt + tools + project context, before any message
        self.cached = 0                       # tokens of the prefix written or read by the last request
        self.last_request_at: datetime | None = None
        self.records: list[dict] = []
        self.sidechain = sidechain
        self.agent_id = agent_id
        self.parent = None
        self.subagents: list["SessionSynth"] = []
        self.meta: dict = {}
        self._n = 0

    # -- low level --------------------------------------------------------------------------------------------
    def _id(self) -> str:
        self._n += 1
        return f"{self.session_id[:8]}-{self.agent_id or 'main'}-{self._n:05d}"

    def _base(self, kind: str) -> dict:
        rec = {"type": kind, "parentUuid": self.records[-1]["uuid"] if self.records else None,
               "isSidechain": self.sidechain, "uuid": str(_uuid.uuid5(_uuid.NAMESPACE_URL, self._id())),
               "timestamp": iso(self.t), "sessionId": self.session_id, "cwd": self.cwd, "gitBranch": "main"}
        if self.agent_id:
            rec["agentId"] = self.agent_id
        return rec

    def wait(self, seconds: float) -> "SessionSynth":
        self.t += timedelta(seconds=seconds)
        return self

    # -- what Claude Code attaches at session start -----------------------------------------------------------
    def startup(self, instructions: list[tuple[str, str]] = (), skills: list[str] = (), skill_chars: int = 0,
                mcp_instructions: dict[str, int] | None = None, deferred_tools: list[str] = ()) -> "SessionSynth":
        if instructions:
            rec = self._base("attachment")
            rec["attachment"] = {"type": "instructions",
                                 "files": [{"path": p, "type": "Project", "content": c} for p, c in instructions]}
            self.records.append(rec)
        if skills:
            rec = self._base("attachment")
            rec["attachment"] = {"type": "skill_listing", "content": "x" * skill_chars, "skillCount": len(skills),
                                 "isInitial": True, "names": list(skills)}
            self.records.append(rec)
        if mcp_instructions:
            rec = self._base("attachment")
            rec["attachment"] = {"type": "mcp_instructions_delta", "addedNames": list(mcp_instructions),
                                 "addedBlocks": ["y" * n for n in mcp_instructions.values()], "removedNames": []}
            self.records.append(rec)
        if deferred_tools:
            rec = self._base("attachment")
            rec["attachment"] = {"type": "deferred_tools_delta", "addedNames": list(deferred_tools),
                                 "addedLines": list(deferred_tools), "removedNames": []}
            self.records.append(rec)
        return self

    # -- conversation -----------------------------------------------------------------------------------------
    def prompt(self, text: str = "Please continue with the next step.", wait: float = 30) -> "SessionSynth":
        self.wait(wait)
        rec = self._base("user")
        rec["message"] = {"role": "user", "content": text}
        rec["promptSource"] = "user"
        self.records.append(rec)
        self.context += tok(text)
        return self

    def call(self, text: str | None = "Working on it.", tools: list[tuple[str, dict, str]] = (), output: int = 250,
             think: float = 8) -> list[str]:
        """One API request: optional text, then tool calls; returns the tool_use ids. Each tool is
        (name, input, result text); the results come back in one user record."""
        self.wait(think)
        ctx = self.context
        if self.last_request_at is not None and (self.t - self.last_request_at).total_seconds() <= self.ttl_s:
            read, write = min(self.cached, ctx), max(0, ctx - self.cached)
        else:
            read, write = 0, ctx
        usage = {"input_tokens": 3, "cache_creation_input_tokens": write, "cache_read_input_tokens": read,
                 "output_tokens": output,
                 "cache_creation": {"ephemeral_1h_input_tokens": write if self.ttl == "1h" else 0,
                                    "ephemeral_5m_input_tokens": 0 if self.ttl == "1h" else write}}
        self.last_request_at = self.t
        self.cached = ctx
        req = f"req_{self._id()}"
        msg = f"msg_{self._id()}"
        blocks: list[dict] = [{"type": "thinking", "thinking": "", "signature": "sig"}]
        if text:
            blocks.append({"type": "text", "text": text})
        ids = []
        for name, inp, _ in tools:
            tid = f"toolu_{self._id()}"
            ids.append(tid)
            blocks.append({"type": "tool_use", "id": tid, "name": name, "input": inp})
        for b in blocks:
            rec = self._base("assistant")
            rec["message"] = {"model": self.model, "id": msg, "type": "message", "role": "assistant",
                              "content": [b], "stop_reason": "tool_use" if tools else "end_turn",
                              "usage": dict(usage)}
            rec["requestId"] = req
            self.records.append(rec)
        self.context += output
        if tools:
            self.wait(2)
            rec = self._base("user")
            rec["message"] = {"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": tid, "content": result}
                for tid, (_, _, result) in zip(ids, tools)]}
            self.records.append(rec)
            for _, _, result in tools:
                self.context += tok(result)
        return ids

    def compact(self, trigger: str = "manual", post_tokens: int = 25000, wait: float = 60) -> "SessionSynth":
        self.wait(wait)
        pre = self.context
        rec = self._base("system")
        rec.update({"subtype": "compact_boundary", "content": "Conversation compacted", "level": "info",
                    "compactMetadata": {"trigger": trigger, "preTokens": pre, "postTokens": post_tokens}})
        self.records.append(rec)
        self.context = post_tokens
        self.cached = 0
        return self

    def subagent(self, agent_type: str = "Explore", description: str = "Look something up",
                 summary: str = "Summary of what was found.", model: str | None = None,
                 base_tokens: int = 12000) -> "SessionSynth":
        """Start a subagent: the main thread calls the Agent tool; the subagent's own transcript is returned to
        be filled; its summary comes back as the tool result when `finish()` is called on it."""
        aid = f"a{len(self.subagents) + 1:016x}"
        sub = SessionSynth(self.session_id, self.cwd, self.t, model or self.model, ttl="5m",
                           base_tokens=base_tokens, sidechain=True, agent_id=aid)
        sub.parent = self
        sub.meta = {"agentType": agent_type, "isBuiltIn": True, "description": description,
                    "model": sub.model, "finished": True}
        sub._summary = summary
        self.subagents.append(sub)
        sub.prompt("Task for the subagent.", wait=1)
        return sub

    def finish(self) -> "SessionSynth":
        """End a subagent: the parent's Agent call returns the summary."""
        parent = self.parent
        parent.t = max(parent.t, self.t)
        parent.call("Delegating.", [("Agent", {"description": self.meta["description"],
                                               "subagent_type": self.meta["agentType"]}, self._summary)])
        return parent

    # -- output -----------------------------------------------------------------------------------------------
    def save(self, directory: Path) -> Path:
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / f"{self.session_id}.jsonl"
        _write_jsonl(path, self.records)
        if self.subagents:
            sd = directory / self.session_id / "subagents"
            sd.mkdir(parents=True, exist_ok=True)
            for sub in self.subagents:
                _write_jsonl(sd / f"agent-{sub.agent_id}.jsonl", sub.records)
                (sd / f"agent-{sub.agent_id}.meta.json").write_text(json.dumps(sub.meta), encoding="utf-8")
        return path


def _write_jsonl(path: Path, records: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def utc(*args: int) -> datetime:
    return datetime(*args, tzinfo=timezone.utc)
