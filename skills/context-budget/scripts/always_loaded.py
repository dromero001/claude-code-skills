#!/usr/bin/env python3
"""What a Claude Code project puts into the context of every session, before any work, and what it costs.

Reads, without changing anything: the CLAUDE.md files Claude Code loads at launch (the project folder and every
folder above it, CLAUDE.local.md, .claude/CLAUDE.md, the user's ~/.claude/CLAUDE.md, unscoped .claude/rules/*.md,
and the files they @import, up to four hops), the auto-memory index (MEMORY.md, first 200 lines or 25 KB), the
descriptions of the user's and the project's skills and agents, the MCP servers configured for the project
(.mcp.json, ~/.claude.json) with whether their tool definitions are deferred (tool search, the default: only
names and server instructions load) or loaded upfront, and the hooks that add text at session start. When the
project's session transcripts are available, it also takes what the latest session actually loaded (the skill
listing, the MCP server instructions, the deferred tool names) and which MCP servers the sessions used.

Tokens are estimated offline as characters / 3.5 (see the README for why and how far off that can be). With
--count-tokens and an ANTHROPIC_API_KEY in the environment, the text of each item is counted with Anthropic's
token counting endpoint instead. With --probe-mcp, stdio MCP servers are started to list their tools (this runs
the commands in your MCP configuration; it is off by default).

Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import queue
import re
import subprocess
import sys
import threading
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

CHARS_PER_TOKEN = 3.5
MEMORY_MAX_LINES, MEMORY_MAX_BYTES = 200, 25 * 1024
CLAUDE_MD_TARGET_LINES = 200
IMPORT_MAX_HOPS = 4
TIMESTAMP = re.compile(r"\b20\d\d-[01]\d-[0-3]\d[ T][0-2]\d:[0-5]\d|\b[0-2]\d:[0-5]\d:[0-5]\d\b")
VOLATILE_WORDS = re.compile(r"(last (updated|session|run|sync)|generated (at|on)|updated at|current time|"
                            r"session started|timestamp)", re.I)
IMPORT = re.compile(r"(?<![\w`])@((?:~|\.{1,2})?/?[\w.\-/\\~]+)")


def est(chars: int) -> int:
    return int(round(chars / CHARS_PER_TOKEN))


def encode_project(path: str) -> str:
    return re.sub(r"[^A-Za-z0-9]", "-", path)


def norm_name(name: str) -> str:
    """How Claude Code writes an MCP server name inside tool names (mcp__<server>__<tool>)."""
    return re.sub(r"[^A-Za-z0-9_-]", "_", name)


@dataclass
class Item:
    category: str          # instructions | memory | skills | agents | mcp | hooks
    name: str
    source: str            # display path
    chars: int = 0
    tokens: int = 0
    loaded: str = "every session"
    measured: bool = False  # True when the size comes from a transcript or the token-counting API
    note: str = ""
    text: str = field(default="", repr=False)

    def to_dict(self) -> dict:
        d = {k: v for k, v in self.__dict__.items() if k != "text"}
        return d


@dataclass
class Ctx:
    project: Path
    home: Path
    transcripts: Path | None
    memory: Path | None
    probe_mcp: bool = False
    items: list[Item] = field(default_factory=list)
    findings: list[dict] = field(default_factory=list)
    mcp: list[dict] = field(default_factory=list)
    measured: dict = field(default_factory=dict)
    sessions_read: int = 0

    def show(self, p: Path) -> str:
        p = Path(p)
        for base, prefix in ((self.project, ""), (self.home, "~/")):
            try:
                return prefix + p.resolve().relative_to(base.resolve()).as_posix()
            except ValueError:
                continue
        return p.as_posix()


def read_text(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def read_json(p: Path) -> dict:
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def frontmatter(text: str) -> dict:
    m = re.match(r"^---\s*\n(.*?)\n---", text, re.S)
    if not m:
        return {}
    out, key = {}, None
    for line in m.group(1).splitlines():
        mm = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if mm:
            key = mm.group(1)
            out[key] = mm.group(2).strip().strip("\"'")
        elif key and line.startswith((" ", "\t")):
            out[key] = (out[key] + " " + line.strip()).strip()
    return out


# -- instruction files -----------------------------------------------------------------------------------------
def _strip_code(text: str) -> str:
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    return re.sub(r"`[^`\n]*`", "", text)


def expand_imports(path: Path, home: Path, hops: int = 0, seen: set | None = None) -> tuple[str, list[Path]]:
    """The file's text with its @imports appended (Claude Code loads them together), and the imported files."""
    seen = seen if seen is not None else set()
    key = str(path.resolve()).lower()
    if key in seen:
        return "", []
    seen.add(key)
    text = read_text(path)
    if hops >= IMPORT_MAX_HOPS:
        return text, []
    extra, files = [], []
    for ref in IMPORT.findall(_strip_code(text)):
        ref = ref.rstrip(".,;:)")
        target = (home / ref[2:]) if ref.startswith("~/") else (path.parent / ref)
        if target.is_file():
            t, f = expand_imports(target, home, hops + 1, seen)
            if t:
                extra.append(t)
                files += [target, *f]
    return "\n".join([text, *extra]), files


def instruction_files(ctx: Ctx) -> list[Path]:
    found: list[Path] = []
    managed = None  # the organisation's managed CLAUDE.md lives in a system folder; not read here
    d = ctx.project.resolve()
    chain = []
    while True:
        chain.append(d)
        if d.parent == d:
            break
        d = d.parent
    for folder in reversed(chain[:-1] if len(chain) > 1 else chain):   # Claude Code skips the filesystem root
        for name in ("CLAUDE.md", ".claude/CLAUDE.md", "CLAUDE.local.md"):
            p = folder / name
            if p.is_file():
                found.append(p)
    has_claude = bool(found)
    if not has_claude:
        for folder in reversed(chain[:-1] if len(chain) > 1 else chain):
            for name in ("AGENTS.md", ".claude/AGENTS.md"):
                if (folder / name).is_file():
                    found.append(folder / name)
    for rules_dir in (ctx.project / ".claude" / "rules", ctx.home / ".claude" / "rules"):
        if rules_dir.is_dir():
            for p in sorted(rules_dir.glob("*.md")):
                if "paths" not in frontmatter(read_text(p)):
                    found.append(p)
    user = ctx.home / ".claude" / "CLAUDE.md"
    if user.is_file():
        found.insert(0, user)
    del managed
    out, seen = [], set()
    for p in found:
        k = str(p.resolve()).lower()
        if k not in seen:
            seen.add(k)
            out.append(p)
    return out


def scan_instructions(ctx: Ctx) -> None:
    for p in instruction_files(ctx):
        text, imports = expand_imports(p, ctx.home)
        lines = read_text(p).count("\n") + 1
        note = f"{lines} lines" + (f", imports {len(imports)} file(s)" if imports else "")
        ctx.items.append(Item("instructions", p.name, ctx.show(p), len(text), est(len(text)), "every session",
                              note=note, text=text))
        tokens = est(len(text))
        if lines > CLAUDE_MD_TARGET_LINES or tokens > 5000:
            ctx.findings.append({
                "kind": "instruction-file-large", "source": ctx.show(p), "tokens": tokens,
                "severity": "high" if tokens >= 20000 else "medium" if tokens >= 5000 else "low",
                "detail": f"{ctx.show(p)} has {lines} lines (~{tokens:,} tokens with its imports) and loads in every "
                          f"session and every subagent that loads project instructions; the documented target is "
                          f"under {CLAUDE_MD_TARGET_LINES} lines. Keep what every task needs; move the rest to "
                          f"skills (loaded on demand), path-scoped rules or docs Claude reads when needed."})
        volatile(ctx, p, text)


def volatile(ctx: Ctx, p: Path, text: str) -> None:
    hits = [ln.strip() for ln in text.splitlines() if TIMESTAMP.search(ln) and
            (VOLATILE_WORDS.search(ln) or re.search(r"\d\d:\d\d:\d\d", ln))]
    if hits:
        ctx.findings.append({
            "kind": "volatile-always-loaded", "source": ctx.show(p), "tokens": est(sum(len(h) for h in hits)),
            "severity": "low", "lines": len(hits),
            "detail": f"{ctx.show(p)} has {len(hits)} line(s) with a time stamp that looks rewritten every session. "
                      f"Claude Code reads the file once at session start, so it does not break the cache within a "
                      f"session, but it makes each session's project context differ, so sessions started in "
                      f"parallel cannot share its cached prefix, and Claude reads a value it does not need."})


# -- memory ------------------------------------------------------------------------------------------------------
def scan_memory(ctx: Ctx) -> None:
    if not ctx.memory:
        return
    idx = ctx.memory / "MEMORY.md"
    if not idx.is_file():
        return
    raw = idx.read_bytes()
    text = raw.decode("utf-8", errors="replace")
    lines = text.splitlines()
    loaded = "\n".join(lines[:MEMORY_MAX_LINES])
    if len(loaded.encode("utf-8")) > MEMORY_MAX_BYTES:
        loaded = loaded.encode("utf-8")[:MEMORY_MAX_BYTES].decode("utf-8", errors="ignore")
    topics = [p for p in ctx.memory.glob("*.md") if p.name != "MEMORY.md"]
    ctx.items.append(Item("memory", "MEMORY.md", ctx.show(idx), len(loaded), est(len(loaded)), "every session",
                          note=f"{len(lines)} lines, {len(raw):,} bytes; {len(topics)} topic file(s) load on demand",
                          text=loaded))
    cut = len(lines) > MEMORY_MAX_LINES or len(raw) > MEMORY_MAX_BYTES
    if cut or est(len(loaded)) > 5000:
        ctx.findings.append({
            "kind": "memory-index-large", "source": ctx.show(idx), "tokens": est(len(loaded)),
            "severity": "medium" if cut or est(len(loaded)) > 8000 else "low",
            "detail": f"MEMORY.md has {len(lines)} lines ({len(raw):,} bytes); Claude Code loads the first "
                      f"{MEMORY_MAX_LINES} lines or {MEMORY_MAX_BYTES // 1024} KB in every session"
                      + (", so the rest is never seen at start" if cut else "")
                      + ". Keep one short line per topic file and the detail in the topic files."})
    volatile(ctx, idx, loaded)


# -- skills and agents ------------------------------------------------------------------------------------------
def skill_dirs(ctx: Ctx) -> list[tuple[str, Path]]:
    out = []
    for scope, base in (("user", ctx.home / ".claude" / "skills"), ("project", ctx.project / ".claude" / "skills")):
        if base.is_dir():
            for p in sorted(base.rglob("SKILL.md")):
                rel = p.relative_to(base).parts
                if len(rel) <= 4 and not any(part.startswith(".") for part in rel):
                    out.append((scope, p))
    installed = read_json(ctx.home / ".claude" / "plugins" / "installed_plugins.json")
    plugins = installed.get("plugins", installed) if installed else {}
    enabled = {}
    for s in settings_files(ctx):
        enabled.update(read_json(s).get("enabledPlugins") or {})
    for name, entries in (plugins or {}).items():
        if enabled and enabled.get(name) is False:
            continue
        for e in entries if isinstance(entries, list) else [entries]:
            ip = Path((e or {}).get("installPath", "")) if isinstance(e, dict) else None
            if ip and (ip / "skills").is_dir():
                out += [("plugin " + name, p) for p in sorted((ip / "skills").glob("*/SKILL.md"))]
    return out


def scan_skills(ctx: Ctx) -> None:
    total, big = 0, []
    for scope, p in skill_dirs(ctx):
        fm = frontmatter(read_text(p))
        desc = fm.get("description", "")
        chars = len(fm.get("name", p.parent.name)) + len(desc)
        total += chars
        ctx.items.append(Item("skills", fm.get("name", p.parent.name), ctx.show(p), chars, est(chars),
                              "every session (name + description; the body loads on demand)", note=scope))
        if len(desc) > 1024:
            big.append((ctx.show(p), len(desc)))
    for base in (ctx.home / ".claude" / "agents", ctx.project / ".claude" / "agents"):
        if base.is_dir():
            for p in sorted(base.glob("*.md")):
                fm = frontmatter(read_text(p))
                chars = len(fm.get("name", p.stem)) + len(fm.get("description", ""))
                ctx.items.append(Item("agents", fm.get("name", p.stem), ctx.show(p), chars, est(chars),
                                      "every session (name + description)"))
    if big:
        ctx.findings.append({
            "kind": "skill-description-long", "source": ", ".join(s for s, _ in big), "severity": "low",
            "tokens": est(sum(n for _, n in big)),
            "detail": f"{len(big)} skill description(s) over 1,024 characters; descriptions are in every session's "
                      f"listing, bodies load on demand - keep the description to when to use the skill."})


# -- settings, MCP, hooks -----------------------------------------------------------------------------------------
def settings_files(ctx: Ctx) -> list[Path]:
    return [p for p in (ctx.home / ".claude" / "settings.json", ctx.project / ".claude" / "settings.json",
                        ctx.project / ".claude" / "settings.local.json") if p.is_file()]


def merged_settings(ctx: Ctx) -> dict:
    out: dict = {"env": {}, "hooks": {}, "disabledMcpjsonServers": [], "enabledMcpjsonServers": []}
    for p in settings_files(ctx):
        d = read_json(p)
        out["env"].update(d.get("env") or {})
        for ev, hs in (d.get("hooks") or {}).items():
            out["hooks"].setdefault(ev, []).extend((h, ctx.show(p)) for h in hs or [])
        out["disabledMcpjsonServers"] += d.get("disabledMcpjsonServers") or []
        out["enabledMcpjsonServers"] += d.get("enabledMcpjsonServers") or []
    return out


def mcp_servers(ctx: Ctx) -> list[dict]:
    servers = []
    for name, cfg in (read_json(ctx.project / ".mcp.json").get("mcpServers") or {}).items():
        servers.append({"name": name, "scope": "project (.mcp.json)", "config": cfg or {}})
    cj = read_json(ctx.home / ".claude.json")
    for name, cfg in (cj.get("mcpServers") or {}).items():
        servers.append({"name": name, "scope": "user (~/.claude.json)", "config": cfg or {}})
    want = str(ctx.project.resolve()).replace("\\", "/").rstrip("/").lower()
    disabled = set()
    for key, proj in (cj.get("projects") or {}).items():
        if key.replace("\\", "/").rstrip("/").lower() == want and isinstance(proj, dict):
            for name, cfg in (proj.get("mcpServers") or {}).items():
                servers.append({"name": name, "scope": "local (~/.claude.json)", "config": cfg or {}})
            disabled |= set(proj.get("disabledMcpServers") or []) | set(proj.get("disabledMcpjsonServers") or [])
    st = merged_settings(ctx)
    disabled |= set(st["disabledMcpjsonServers"])
    for s in servers:
        s["disabled"] = s["name"] in disabled
    return servers


def tool_search_on(ctx: Ctx) -> tuple[bool, str]:
    v = os.environ.get("ENABLE_TOOL_SEARCH") or str(merged_settings(ctx)["env"].get("ENABLE_TOOL_SEARCH") or "")
    if v.lower() == "false":
        return False, "ENABLE_TOOL_SEARCH=false"
    if v.lower().startswith("auto"):
        return True, f"ENABLE_TOOL_SEARCH={v} (upfront below the threshold)"
    return True, "default"


def probe_stdio(cfg: dict, cwd: Path | None = None, timeout: float = 20.0) -> list[dict] | None:
    """Start a stdio MCP server, ask for its tools, stop it. None when it cannot be probed."""
    cmd = cfg.get("command")
    if not cmd or cfg.get("type") not in (None, "stdio"):
        return None
    env = dict(os.environ)
    env.update({k: str(v) for k, v in (cfg.get("env") or {}).items()})
    try:
        proc = subprocess.Popen([cmd, *[str(a) for a in cfg.get("args") or []]], stdin=subprocess.PIPE,
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=env, cwd=cfg.get("cwd") or cwd)
    except OSError:
        return None
    lines: queue.Queue = queue.Queue()
    threading.Thread(target=lambda: [lines.put(ln) for ln in proc.stdout], daemon=True).start()

    def send(obj):
        proc.stdin.write((json.dumps(obj) + "\n").encode())
        proc.stdin.flush()

    def wait_for(rid):
        while True:
            try:
                ln = lines.get(timeout=timeout)
            except queue.Empty:
                return None
            try:
                msg = json.loads(ln)
            except (json.JSONDecodeError, UnicodeDecodeError):
                continue
            if isinstance(msg, dict) and msg.get("id") == rid:
                return msg

    try:
        send({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
            "protocolVersion": "2025-06-18", "capabilities": {},
            "clientInfo": {"name": "context-budget", "version": "1"}}})
        if not wait_for(1):
            return None
        send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        tools, cursor, rid = [], None, 2
        while True:
            send({"jsonrpc": "2.0", "id": rid, "method": "tools/list", "params": {"cursor": cursor} if cursor else {}})
            msg = wait_for(rid)
            if not msg or "result" not in msg:
                return tools or None
            tools += msg["result"].get("tools") or []
            cursor = msg["result"].get("nextCursor")
            rid += 1
            if not cursor or rid > 50:
                return tools
    except OSError:
        return None
    finally:
        try:
            proc.kill()
            proc.wait(timeout=5)
        except (OSError, subprocess.TimeoutExpired):
            pass
        for stream in (proc.stdin, proc.stdout):
            try:
                stream.close()
            except OSError:
                pass


def scan_mcp(ctx: Ctx) -> None:
    servers = mcp_servers(ctx)
    search, why = tool_search_on(ctx)
    used = ctx.measured.get("mcp_used", {})
    deferred_counts = ctx.measured.get("deferred_mcp_tools", {})
    instr = ctx.measured.get("mcp_instructions_chars", {})
    for s in servers:
        cfg, n = s["config"], norm_name(s["name"])
        upfront = cfg.get("alwaysLoad") is True or not search
        tools = probe_stdio(cfg, ctx.project) if (ctx.probe_mcp and not s["disabled"]) else None
        tool_count = len(tools) if tools is not None else deferred_counts.get(n)
        if tools is not None:
            defs = sum(len(json.dumps(t)) for t in tools)
            names = sum(len(t.get("name", "")) + len(n) + 7 for t in tools)
        else:
            defs, names = None, (tool_count or 0) * (len(n) + 25)
        chars_instr = next((v for k, v in instr.items() if norm_name(k) == n or k == s["name"]), 0)
        if s["disabled"]:
            cost, mode = 0, "disabled"
        elif upfront:
            cost = est(defs) + est(chars_instr) if defs is not None else None
            mode = "upfront (alwaysLoad)" if cfg.get("alwaysLoad") is True else f"upfront ({why})"
        else:
            cost, mode = est(names + chars_instr), "deferred (names and server instructions only)"
        entry = {"name": s["name"], "scope": s["scope"], "mode": mode, "tools": tool_count,
                 "tokens": cost, "sessions_using": used.get(n, 0), "sessions_read": ctx.sessions_read}
        ctx.mcp.append(entry)
        ctx.items.append(Item("mcp", s["name"], s["scope"], 0, cost or 0, "every request" if not s["disabled"] else "no",
                              measured=tools is not None or n in deferred_counts,
                              note=f"{mode}; tools: {tool_count if tool_count is not None else 'unknown'}"))
        if s["disabled"]:
            continue
        if ctx.sessions_read >= 3 and used.get(n, 0) == 0:
            size = (f"~{cost:,} tokens" if cost is not None else
                    "an unknown size (run with --probe-mcp, or check /context)")
            ctx.findings.append({
                "kind": "mcp-unused", "source": s["scope"], "server": s["name"], "tokens": cost or 0,
                "severity": ("high" if (cost or 0) >= 10000 else "medium") if upfront else "low",
                "detail": f"MCP server '{s['name']}' ({s['scope']}) was not used in any of the last "
                          f"{ctx.sessions_read} sessions; its tools are {mode} and cost {size} in every request. "
                          f"Disable it for this project (/mcp) or remove it."
                          + ("" if upfront else " With tool search on, the saving is small.")})
        elif upfront and ((cost or 0) >= 5000 or (tool_count or 0) >= 20):
            ctx.findings.append({
                "kind": "mcp-upfront", "source": s["scope"], "server": s["name"], "tokens": cost or 0,
                "severity": "medium",
                "detail": f"MCP server '{s['name']}' loads {tool_count or 'its'} tool definitions upfront ({mode}); "
                          f"with tool search they would load only when used."})
    configured = {norm_name(s["name"]) for s in servers}
    for name, count in deferred_counts.items():
        if name not in configured:   # a claude.ai connector or a plugin's server: not in the project's config
            chars_instr = next((v for k, v in instr.items() if norm_name(k) == name), 0)
            cost = est(count * (len(name) + 25) + chars_instr)
            ctx.items.append(Item("mcp", name, "latest transcript (connector or plugin)", 0, cost, "every request",
                                  measured=True, note=f"deferred; {count} tool name(s); used in "
                                  f"{used.get(name, 0)} of {ctx.sessions_read} sessions"))
    if not search and any(not s["disabled"] for s in servers):
        ctx.findings.append({
            "kind": "tool-search-off", "source": "settings env", "tokens": 0, "severity": "medium",
            "detail": "ENABLE_TOOL_SEARCH=false: every MCP tool definition is sent with every request. Remove it "
                      "unless a gateway or model needs it."})


def scan_hooks(ctx: Ctx) -> None:
    st = merged_settings(ctx)
    for ev, entries in st["hooks"].items():
        for entry, source in entries:
            for h in (entry or {}).get("hooks") or []:
                cmd = str(h.get("command") or "")
                if ev in ("SessionStart", "UserPromptSubmit"):
                    ctx.items.append(Item("hooks", ev, source, 0, 0,
                                          "every session" if ev == "SessionStart" else "every prompt",
                                          note="its output is added to the context (size not measured)"))
                target = re.search(r"[\w./~-]*(CLAUDE(\.local)?|MEMORY)\.md", cmd)
                if target and re.search(r">|Set-Content|Out-File|Add-Content|write|sed -i|tee", cmd, re.I):
                    ctx.findings.append({
                        "kind": "volatile-always-loaded", "source": source, "tokens": 0, "severity": "low",
                        "detail": f"a {ev} hook in {source} rewrites an always-loaded file ({target.group(0)}); "
                                  f"each session then starts with a different project context."})


# -- transcripts ----------------------------------------------------------------------------------------------
def read_transcripts(ctx: Ctx, last: int = 10) -> None:
    if not ctx.transcripts or not ctx.transcripts.is_dir():
        return
    files = sorted((p for p in ctx.transcripts.glob("*.jsonl") if p.is_file()),
                   key=lambda p: (p.stat().st_mtime, p.name), reverse=True)[:last]
    used: dict[str, int] = {}
    latest_startup = None
    for f in files:
        servers, startup, seen_request = set(), {}, False
        try:
            fh = f.open(encoding="utf-8", errors="replace")
        except OSError:
            continue
        with fh:
            for line in fh:
                if '"mcp__' not in line and '"attachment"' not in line and '"assistant"' not in line:
                    continue
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if rec.get("type") == "assistant":
                    seen_request = True
                    for b in (rec.get("message") or {}).get("content") or []:
                        if isinstance(b, dict) and b.get("type") == "tool_use" and str(b.get("name", "")).startswith("mcp__"):
                            parts = b["name"].split("__")
                            if len(parts) >= 3:
                                servers.add(parts[1])
                elif rec.get("type") == "attachment" and not seen_request:
                    a = rec.get("attachment") or {}
                    if a.get("type") == "skill_listing":
                        startup["skill_listing_chars"] = len(a.get("content") or "")
                        startup["skill_count"] = a.get("skillCount")
                    elif a.get("type") == "mcp_instructions_delta":
                        for n, b in zip(a.get("addedNames") or [], a.get("addedBlocks") or []):
                            startup.setdefault("mcp_instructions_chars", {})[n] = len(b or "")
                    elif a.get("type") == "deferred_tools_delta":
                        for n in a.get("addedNames") or []:
                            parts = n.split("__")
                            if len(parts) >= 3 and parts[0] == "mcp":
                                d = startup.setdefault("deferred_mcp_tools", {})
                                d[parts[1]] = d.get(parts[1], 0) + 1
                    elif a.get("type") == "agent_listing_delta":
                        startup["agent_listing_chars"] = sum(len(x) for x in a.get("addedLines") or [])
        for s in servers:
            used[s] = used.get(s, 0) + 1
        if latest_startup is None and startup:
            latest_startup = startup
    ctx.sessions_read = len(files)
    ctx.measured["mcp_used"] = used
    if latest_startup:
        ctx.measured.update(latest_startup)


def measured_items(ctx: Ctx) -> None:
    m = ctx.measured
    if m.get("skill_listing_chars"):
        ctx.items.append(Item("skills", f"skill listing ({m.get('skill_count')} skills, built-in ones included)",
                              "latest transcript", m["skill_listing_chars"], est(m["skill_listing_chars"]),
                              "every session", measured=True))
    if m.get("agent_listing_chars"):
        ctx.items.append(Item("agents", "agent listing", "latest transcript", m["agent_listing_chars"],
                              est(m["agent_listing_chars"]), "every session", measured=True))


# -- token counting API ------------------------------------------------------------------------------------------
def api_count(text: str, model: str, key: str, urlopen=urllib.request.urlopen) -> int:
    body = json.dumps({"model": model, "messages": [{"role": "user", "content": text or "."}]}).encode()
    req = urllib.request.Request("https://api.anthropic.com/v1/messages/count_tokens", data=body, headers={
        "x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    with urlopen(req, timeout=30) as r:
        return int(json.loads(r.read())["input_tokens"])


def count_with_api(ctx: Ctx, model: str, key: str, urlopen=urllib.request.urlopen) -> None:
    base = api_count(".", model, key, urlopen)
    for it in ctx.items:
        if it.text:
            it.tokens = max(0, api_count(it.text, model, key, urlopen) - base)
            it.measured = True


# -- report -----------------------------------------------------------------------------------------------------
def analyse(project: Path, home: Path, transcripts: Path | None = None, memory: Path | None = None,
            probe_mcp: bool = False, last: int = 10) -> Ctx:
    project, home = Path(project), Path(home)
    if transcripts is None:
        transcripts = home / ".claude" / "projects" / encode_project(str(project.resolve()))
        if not transcripts.is_dir():   # moved project or a copy: the one folder named after the project folder
            tail = "-" + encode_project(project.resolve().name).lower()
            base = home / ".claude" / "projects"
            found = [d for d in base.glob("*") if d.is_dir() and d.name.lower().endswith(tail)] if base.is_dir() else []
            if len(found) == 1:
                transcripts = found[0]
                print(f"always_loaded: using transcripts in {found[0].name} (same project folder name)",
                      file=sys.stderr)
    if memory is None:
        memory = Path(transcripts) / "memory"
    ctx = Ctx(project=project, home=home, transcripts=Path(transcripts), memory=Path(memory), probe_mcp=probe_mcp)
    read_transcripts(ctx, last)
    scan_instructions(ctx)
    scan_memory(ctx)
    scan_skills(ctx)
    measured_items(ctx)
    scan_mcp(ctx)
    scan_hooks(ctx)
    return ctx


def to_report(ctx: Ctx) -> dict:
    sev = {"high": 0, "medium": 1, "low": 2}
    findings = sorted(ctx.findings, key=lambda f: (sev.get(f["severity"], 3), -(f.get("tokens") or 0)))
    by_cat: dict[str, int] = {}
    for it in ctx.items:
        if it.category == "skills" and it.source == "latest transcript":
            continue  # the measured listing already includes the file-based descriptions
        by_cat[it.category] = by_cat.get(it.category, 0) + (it.tokens or 0)
    if ctx.measured.get("skill_listing_chars"):
        by_cat["skills"] = est(ctx.measured["skill_listing_chars"])
    return {"generated_by": "context-budget/always_loaded.py", "project": ctx.show(ctx.project) or ".",
            "sessions_read": ctx.sessions_read, "tokens_by_category": by_cat,
            "total_tokens": sum(by_cat.values()),
            "items": [it.to_dict() for it in ctx.items], "mcp_servers": ctx.mcp, "findings": findings}


def render_markdown(rep: dict) -> str:
    out = ["# Always loaded", "",
           f"Estimated tokens this project puts in the context before any work: **~{rep['total_tokens']:,}** "
           f"(not counting Claude Code's own system prompt and built-in tools). By category: "
           + ", ".join(f"{k} ~{v:,}" for k, v in rep["tokens_by_category"].items()) + ".", "",
           f"Session transcripts read for usage: {rep['sessions_read']}.", "",
           "| Category | Item | Source | Tokens | Loaded | Notes |", "|---|---|---|---|---|---|"]
    for it in sorted(rep["items"], key=lambda i: -(i["tokens"] or 0)):
        out.append(f"| {it['category']} | {it['name']} | {it['source']} | "
                   f"{'~' if not it['measured'] else ''}{it['tokens']:,} | {it['loaded']} | {it['note']} |")
    out += ["", "## Findings", ""]
    if not rep["findings"]:
        out.append("None: instruction files and the memory index are within the documented sizes, every MCP server "
                   "is used or deferred, and nothing always-loaded looks rewritten every session.")
    for i, f in enumerate(rep["findings"], 1):
        out.append(f"{i}. **[{f['severity']}] {f['kind']}** - {f['detail']}")
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--project", default=".", help="project folder (default: cwd)")
    ap.add_argument("--home", default=str(Path.home()), help="home folder holding .claude and .claude.json")
    ap.add_argument("--transcripts", help="the project's transcript folder (default: ~/.claude/projects/<encoded>)")
    ap.add_argument("--memory", help="the auto-memory folder (default: <transcripts>/memory)")
    ap.add_argument("--last", type=int, default=10, help="sessions to read for MCP usage (default 10)")
    ap.add_argument("--probe-mcp", action="store_true", help="start stdio MCP servers to list their tools")
    ap.add_argument("--count-tokens", action="store_true",
                    help="count tokens with Anthropic's count_tokens endpoint (needs ANTHROPIC_API_KEY)")
    ap.add_argument("--model", default="claude-opus-5-5", help="model for --count-tokens")
    ap.add_argument("--json", help="write the report as JSON to this file")
    ap.add_argument("--md", help="write the Markdown report to this file (default: print it)")
    a = ap.parse_args(argv)
    if not Path(a.project).is_dir():
        print(f"always_loaded: not a folder: {a.project}", file=sys.stderr)
        return 2
    ctx = analyse(Path(a.project), Path(a.home), Path(a.transcripts) if a.transcripts else None,
                  Path(a.memory) if a.memory else None, a.probe_mcp, a.last)
    if a.count_tokens:
        key = os.environ.get("ANTHROPIC_API_KEY")
        if not key:
            print("always_loaded: --count-tokens needs ANTHROPIC_API_KEY; using the offline estimate",
                  file=sys.stderr)
        else:
            try:
                count_with_api(ctx, a.model, key)
            except Exception as e:  # network, auth: fall back to the estimate, say so
                print(f"always_loaded: token counting failed ({type(e).__name__}); using the offline estimate",
                      file=sys.stderr)
    rep = to_report(ctx)
    md = render_markdown(rep)
    if a.json:
        Path(a.json).write_text(json.dumps(rep, indent=1, ensure_ascii=False), encoding="utf-8")
    if a.md:
        Path(a.md).write_text(md, encoding="utf-8")
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
