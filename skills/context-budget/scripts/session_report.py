#!/usr/bin/env python3
"""Where the tokens of Claude Code sessions went, from their transcripts.

Reads the JSON Lines transcripts Claude Code keeps under ~/.claude/projects/<project>/<session>.jsonl (and the
subagent transcripts beside them) and reports, per session: prompts, API requests, input / cache-read /
cache-write / output tokens and their cache-price-weighted total, the cache hit ratio, compactions, cache misses
and their likely cause (an idle gap longer than the cache TTL, a model switch, something else), the largest tool
results, files read again without an edit in between, how large the context stays, what was loaded at session
start, and the share of tokens spent in subagents. Then the findings, ranked by weighted tokens.

Privacy: the report holds tool names, skill and MCP server names, file paths (relative to the project, or
hashed with --hash-paths), sizes, counts and times. It never contains message text, tool inputs or outputs,
commands or prompts. The transcripts are only read.

Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import statistics
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

CHARS_PER_TOKEN = 3.5          # estimate for tool results and files; see README "How tokens are estimated"
EDIT_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}

# Input price in USD per million tokens and the cache-read multiplier, by model id prefix (API list prices as
# published by Anthropic, cached 2026-11-03). Output costs 5x input on all of them; cache writes cost 1.25x
# input (5-minute TTL) or 2x (1-hour TTL). Unknown models: multiplier 0.1, no USD.
PRICES = {
    "claude-fable-5-2": (8.0, 0.025), "claude-mythos-5-2": (8.0, 0.025),
    "claude-fable-5-1": (10.0, 0.025), "claude-mythos-5-1": (10.0, 0.025), "claude-fable-5": (10.0, 0.1),
    "claude-opus-5-5": (4.0, 0.05), "claude-opus-5": (5.0, 0.1), "claude-opus-4-8": (5.0, 0.1),
    "claude-opus-4-7": (5.0, 0.1), "claude-opus-4-6": (5.0, 0.1),
    "claude-sonnet-5-5": (2.0, 0.05), "claude-sonnet-5": (2.0, 0.1), "claude-sonnet-4-6": (3.0, 0.1),
    "claude-haiku-5-5": (0.10, 0.1), "claude-haiku-4-5": (1.0, 0.1),
}


def price(model: str) -> tuple[float | None, float]:
    for prefix in sorted(PRICES, key=len, reverse=True):
        if (model or "").startswith(prefix):
            return PRICES[prefix]
    return None, 0.1


def est_tokens(chars: int) -> int:
    return int(round(chars / CHARS_PER_TOKEN))


def encode_project(path: str) -> str:
    """The folder name Claude Code uses for a project's transcripts: every non-alphanumeric character -> '-'."""
    return re.sub(r"[^A-Za-z0-9]", "-", path)


def parse_ts(s: str | None) -> datetime | None:
    if not s:
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None


# -- model ------------------------------------------------------------------------------------------------------
@dataclass
class Request:
    """One API request; Claude Code writes one record per content block, all with the same usage."""
    key: str
    ts: datetime | None
    model: str
    input: int = 0
    cache_read: int = 0
    cache_write: int = 0
    cw_5m: int = 0
    cw_1h: int = 0
    output: int = 0
    order: int = 0

    @property
    def context(self) -> int:
        return self.input + self.cache_read + self.cache_write


def weighted(r: Request) -> float:
    """Input-equivalent tokens: what the request costs in units of one uncached input token."""
    _, cr = price(r.model)
    cw_other = max(0, r.cache_write - r.cw_5m - r.cw_1h)
    return r.input + r.cache_read * cr + (r.cw_5m + cw_other) * 1.25 + r.cw_1h * 2.0 + r.output * 5.0


@dataclass
class ToolCall:
    id: str
    name: str
    order: int
    request_index: int
    file: str | None = None
    offset: object = None
    limit: object = None
    result_chars: int = 0


@dataclass
class Loaded:
    path: Path
    session_id: str
    cwd: str
    requests: list[Request] = field(default_factory=list)
    sidechain_requests: list[Request] = field(default_factory=list)
    tools: list[ToolCall] = field(default_factory=list)
    prompts: int = 0
    compactions: list[dict] = field(default_factory=list)
    startup: dict = field(default_factory=dict)
    first_ts: datetime | None = None
    last_ts: datetime | None = None
    subagents: list[tuple[dict, list[Request]]] = field(default_factory=list)


def _records(path: Path):
    with path.open(encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(rec, dict):
                yield rec


def _usage_into(req: Request, usage: dict) -> None:
    cc = usage.get("cache_creation") or {}
    req.input = max(req.input, int(usage.get("input_tokens") or 0))
    req.cache_read = max(req.cache_read, int(usage.get("cache_read_input_tokens") or 0))
    req.cache_write = max(req.cache_write, int(usage.get("cache_creation_input_tokens") or 0))
    req.cw_5m = max(req.cw_5m, int(cc.get("ephemeral_5m_input_tokens") or 0))
    req.cw_1h = max(req.cw_1h, int(cc.get("ephemeral_1h_input_tokens") or 0))
    req.output = max(req.output, int(usage.get("output_tokens") or 0))


def _result_chars(content) -> int:
    if isinstance(content, str):
        return len(content)
    if isinstance(content, list):
        return sum(len(b.get("text") or "") for b in content if isinstance(b, dict) and b.get("type") == "text")
    return 0


def _is_prompt(rec: dict) -> bool:
    if rec.get("isMeta") or rec.get("isCompactSummary") or rec.get("toolUseResult") is not None:
        return False
    content = (rec.get("message") or {}).get("content")
    if isinstance(content, str):
        return bool(content.strip())
    if isinstance(content, list):
        kinds = {b.get("type") for b in content if isinstance(b, dict)}
        return "text" in kinds and "tool_result" not in kinds
    return False


def _requests_only(path: Path) -> list[Request]:
    reqs: dict[str, Request] = {}
    for i, rec in enumerate(_records(path)):
        if rec.get("type") == "assistant":
            _add_request(reqs, rec, i)
    return [r for r in reqs.values() if r.context or r.output]


def _add_request(reqs: dict[str, Request], rec: dict, order: int) -> Request | None:
    msg = rec.get("message") or {}
    usage = msg.get("usage")
    if not isinstance(usage, dict) or msg.get("model") == "<synthetic>":
        return None
    key = rec.get("requestId") or msg.get("id") or rec.get("uuid") or str(order)
    req = reqs.get(key)
    if req is None:
        req = reqs[key] = Request(key=key, ts=parse_ts(rec.get("timestamp")), model=msg.get("model") or "",
                                  order=order)
    _usage_into(req, usage)
    return req


def load_session(path: Path) -> Loaded:
    path = Path(path)
    s = Loaded(path=path, session_id=path.stem, cwd="")
    main: dict[str, Request] = {}
    side: dict[str, Request] = {}
    calls: dict[str, ToolCall] = {}
    seen_request = False
    for i, rec in enumerate(_records(path)):
        ts = parse_ts(rec.get("timestamp"))
        if ts:
            s.first_ts = s.first_ts or ts
            s.last_ts = ts
        if rec.get("cwd") and not s.cwd:
            s.cwd = rec["cwd"]
        if rec.get("sessionId") and s.session_id == path.stem and rec["sessionId"] != path.stem:
            s.session_id = rec["sessionId"]
        kind = rec.get("type")
        if kind == "assistant":
            target = side if rec.get("isSidechain") else main
            req = _add_request(target, rec, i)
            if req is None or target is side:
                continue
            seen_request = True
            index = list(main).index(req.key)
            for b in (rec.get("message") or {}).get("content") or []:
                if isinstance(b, dict) and b.get("type") == "tool_use":
                    inp = b.get("input") if isinstance(b.get("input"), dict) else {}
                    calls[b.get("id", "")] = ToolCall(
                        id=b.get("id", ""), name=b.get("name", "?"), order=i, request_index=index,
                        file=inp.get("file_path") or inp.get("notebook_path"),
                        offset=inp.get("offset"), limit=inp.get("limit"))
        elif kind == "user" and not rec.get("isSidechain"):
            if _is_prompt(rec):
                s.prompts += 1
            content = (rec.get("message") or {}).get("content")
            if isinstance(content, list):
                for b in content:
                    if isinstance(b, dict) and b.get("type") == "tool_result" and b.get("tool_use_id") in calls:
                        calls[b["tool_use_id"]].result_chars += _result_chars(b.get("content"))
        elif kind == "system" and rec.get("subtype") == "compact_boundary":
            m = rec.get("compactMetadata") or {}
            s.compactions.append({"order": i, "time": rec.get("timestamp"), "trigger": m.get("trigger"),
                                  "pre_tokens": m.get("preTokens"), "post_tokens": m.get("postTokens")})
        elif kind == "attachment" and not seen_request:
            _startup(s.startup, rec.get("attachment") or {})
    s.requests = sorted((r for r in main.values() if r.context or r.output), key=lambda r: r.order)
    s.sidechain_requests = [r for r in side.values() if r.context or r.output]
    s.tools = sorted(calls.values(), key=lambda c: c.order)
    sub_dir = path.parent / path.stem / "subagents"
    if sub_dir.is_dir():
        for sp in sorted(sub_dir.glob("*.jsonl")):
            meta_path = sp.with_name(sp.stem + ".meta.json")
            try:
                meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.is_file() else {}
            except (OSError, json.JSONDecodeError):
                meta = {}
            s.subagents.append((meta, _requests_only(sp)))
    return s


def _startup(st: dict, att: dict) -> None:
    t = att.get("type")
    if t == "instructions":
        st.setdefault("instruction_files", []).extend(
            {"path": f.get("path", ""), "type": f.get("type", ""), "chars": len(f.get("content") or "")}
            for f in att.get("files") or [] if isinstance(f, dict))
    elif t == "skill_listing":
        st["skills"] = {"count": att.get("skillCount") or len(att.get("names") or []),
                        "chars": len(att.get("content") or "")}
    elif t == "mcp_instructions_delta":
        for name, block in zip(att.get("addedNames") or [], att.get("addedBlocks") or []):
            st.setdefault("mcp_instructions_chars", {})[name] = len(block or "")
    elif t == "deferred_tools_delta":
        for name in att.get("addedNames") or []:
            parts = name.split("__")
            if len(parts) >= 3 and parts[0] == "mcp":
                st.setdefault("deferred_mcp_tools", {}).setdefault(parts[1], 0)
                st["deferred_mcp_tools"][parts[1]] += 1
            else:
                st["deferred_builtin_tools"] = st.get("deferred_builtin_tools", 0) + 1
    elif t == "agent_listing_delta":
        st["agent_listing_chars"] = st.get("agent_listing_chars", 0) + sum(len(x) for x in att.get("addedLines") or [])


# -- analysis ---------------------------------------------------------------------------------------------------
@dataclass
class Options:
    hash_paths: bool = False
    min_prefix: int = 20000          # tokens; smaller prefixes are cheap to rebuild
    giant_chars: int = 40000         # a tool result this large (~11K tokens) is a finding
    large_context: int = 150000      # tokens
    top: int = 5
    home: str | None = None


def show_path(p: str, cwd: str, opt: Options) -> str:
    norm = p.replace("\\", "/")
    if opt.hash_paths:
        ext = os.path.splitext(norm)[1][:8]
        return "file-" + hashlib.sha256(norm.lower().encode()).hexdigest()[:10] + ext
    base = (cwd or "").replace("\\", "/").rstrip("/")
    if base and norm.lower().startswith(base.lower() + "/"):
        return norm[len(base) + 1:]
    home = (opt.home or str(Path.home())).replace("\\", "/").rstrip("/")
    if home and norm.lower().startswith(home.lower() + "/"):
        return "~/" + norm[len(home) + 1:]
    segs = norm.split("/")
    if ".claude" in segs:
        return "~/" + "/".join(segs[segs.index(".claude"):])
    return ".../" + segs[-1]


def _ttl_seconds(prev: Request, default: int) -> int:
    if prev.cw_1h > 0:
        return 3600
    if prev.cw_5m > 0:
        return 300
    return default


def _severity(weighted_tokens: float) -> str:
    return "high" if weighted_tokens >= 500_000 else "medium" if weighted_tokens >= 100_000 else "low"


def analyse_session(s: Loaded, opt: Options = Options()) -> dict:
    reqs = s.requests
    t = {k: sum(getattr(r, k) for r in reqs) for k in ("input", "cache_read", "cache_write", "cw_5m", "cw_1h",
                                                        "output")}
    total_in = t["input"] + t["cache_read"] + t["cache_write"]
    w_main = sum(weighted(r) for r in reqs)
    models = sorted({r.model for r in reqs if r.model})
    usd = 0.0
    usd_known = bool(reqs)
    for r in reqs + s.sidechain_requests + [x for _, rs in s.subagents for x in rs]:
        p, _ = price(r.model)
        if p is None:
            usd_known = False
        else:
            usd += weighted(r) * p / 1e6
    ttl = "1h" if t["cw_1h"] > t["cw_5m"] else "5m" if t["cache_write"] else "unknown"
    default_ttl = 3600 if ttl == "1h" else 300
    findings: list[dict] = []
    sid = s.session_id

    # cache misses, idle gaps, expected rebuilds
    gaps, misses, rebuilds, survived = [], [], 0, 0
    comp_orders = [c["order"] for c in s.compactions]
    for prev, cur in zip(reqs, reqs[1:]):
        if not (prev.ts and cur.ts) or prev.context < opt.min_prefix:
            continue
        gap = (cur.ts - prev.ts).total_seconds()
        ttl_s = _ttl_seconds(prev, default_ttl)
        missed = cur.cache_read < 0.5 * prev.context
        compacted = any(prev.order < o < cur.order for o in comp_orders)
        if gap > ttl_s:
            gaps.append({"after_request": reqs.index(prev), "minutes": round(gap / 60, 1),
                         "prefix_tokens": prev.context, "cache_missed": missed and not compacted,
                         "rewritten_tokens": cur.cache_write if missed else 0})
        elif gap > 300 and not missed:
            survived += 1
        if not missed:
            continue
        if compacted:
            rebuilds += 1
        elif gap > ttl_s:
            pass  # counted with the idle gaps
        else:
            cause = ("model switch (%s -> %s)" % (prev.model, cur.model) if cur.model != prev.model else
                     "prefix changed within the TTL: tool definitions, MCP servers, plugins, effort or fast mode "
                     "changed, images dropped, or a resumed session")
            misses.append({"request": reqs.index(cur), "rewritten_tokens": cur.cache_write, "cause": cause,
                           "extra_weighted": round(weighted(cur) - weighted(Request(
                               "x", None, cur.model, cur.input, cur.context - cur.input, 0, 0, 0, cur.output)))})
    expired = [g for g in gaps if g["cache_missed"]]
    if expired:
        wmult = 2.0 if ttl == "1h" else 1.25
        _, cr = price(models[-1] if models else "")
        extra = sum(g["rewritten_tokens"] * wmult - g["prefix_tokens"] * cr for g in expired)
        findings.append({
            "kind": "cache-expired-after-idle", "session": sid, "severity": _severity(extra),
            "tokens": sum(g["rewritten_tokens"] for g in expired), "weighted": round(extra),
            "detail": f"{len(expired)} idle gap(s) longer than the {ttl} cache TTL (longest "
                      f"{max(g['minutes'] for g in expired)} min) made the next request rewrite a prefix of up to "
                      f"{max(g['prefix_tokens'] for g in expired):,} tokens",
            "evidence": {"gaps": len(expired), "ttl": ttl}})
    for m in misses:
        findings.append({"kind": "cache-miss", "session": sid, "severity": _severity(m["extra_weighted"]),
                         "tokens": m["rewritten_tokens"], "weighted": m["extra_weighted"],
                         "detail": f"request {m['request']} rewrote {m['rewritten_tokens']:,} cached tokens: "
                                   f"{m['cause']}", "evidence": {"request": m["request"]}})

    # tool results
    after_compaction = {}
    for c in s.tools:
        nxt = [o for o in comp_orders if o > c.order]
        limit_order = nxt[0] if nxt else float("inf")
        after_compaction[c.id] = sum(1 for r in reqs if c.order < r.order < limit_order)
    largest = sorted(s.tools, key=lambda c: c.result_chars, reverse=True)[:opt.top]
    _, cr_main = price(models[-1] if models else "")
    wmult_main = 2.0 if ttl == "1h" else 1.25
    for c in s.tools:
        if c.result_chars >= opt.giant_chars:
            tk = est_tokens(c.result_chars)
            k = after_compaction[c.id]
            carried = tk * wmult_main + tk * cr_main * k
            findings.append({
                "kind": "giant-tool-result", "session": sid, "severity": _severity(carried), "tokens": tk,
                "weighted": round(carried),
                "detail": f"{c.name} returned {c.result_chars:,} characters (~{tk:,} tokens)"
                          + (f" from {show_path(c.file, s.cwd, opt)}" if c.file else "")
                          + f"; it stayed in the context for {k} more request(s)",
                "evidence": {"tool": c.name, "chars": c.result_chars, "requests_after": k}})

    # repeated reads
    reads: dict[str, dict] = {}
    last_key_since_edit: dict[str, set] = {}
    for c in s.tools:
        if not c.file:
            continue
        f = c.file.replace("\\", "/")
        if c.name in EDIT_TOOLS:
            last_key_since_edit[f] = set()
            if f in reads:
                reads[f]["edits"] += 1
            continue
        if c.name != "Read":
            continue
        r = reads.setdefault(f, {"file": show_path(f, s.cwd, opt), "reads": 0, "redundant": 0, "edits": 0,
                                 "chars": 0, "redundant_chars": 0})
        r["reads"] += 1
        r["chars"] += c.result_chars
        key = (str(c.offset), str(c.limit))
        seen = last_key_since_edit.setdefault(f, set())
        if key in seen:
            r["redundant"] += 1
            r["redundant_chars"] += c.result_chars
        seen.add(key)
    repeated = sorted((r for r in reads.values() if r["reads"] > 1),
                      key=lambda r: (r["redundant_chars"], r["reads"]), reverse=True)
    for r in repeated:
        if r["redundant"] >= 2:
            tk = est_tokens(r["redundant_chars"])
            findings.append({
                "kind": "repeated-read", "session": sid, "severity": _severity(tk * wmult_main),
                "tokens": tk, "weighted": round(tk * wmult_main),
                "detail": f"{r['file']} was read {r['reads']} times; {r['redundant']} of those re-read the same "
                          f"range with no edit in between (~{tk:,} tokens added again to the context)",
                "evidence": {"file": r["file"], "reads": r["reads"], "redundant": r["redundant"]}})

    # context size
    contexts = [r.context for r in reqs]
    big = [c for c in contexts if c > opt.large_context]
    if len(reqs) >= 20 and len(big) >= 0.5 * len(reqs):
        over = sum(c - opt.large_context for c in big)
        _, cr = price(models[-1] if models else "")
        findings.append({
            "kind": "large-context", "session": sid, "severity": _severity(over * cr), "tokens": over,
            "weighted": round(over * cr),
            "detail": f"{len(big)} of {len(reqs)} requests carried more than {opt.large_context:,} tokens "
                      f"(median {int(statistics.median(contexts)):,}); every request re-reads all of it",
            "evidence": {"requests_over": len(big), "median_context": int(statistics.median(contexts))}})

    # subagents
    sub_reqs = [(m.get("agentType") or "subagent", rs) for m, rs in s.subagents]
    if s.sidechain_requests:
        sub_reqs.append(("sidechain", s.sidechain_requests))
    w_sub = sum(weighted(r) for _, rs in sub_reqs for r in rs)
    by_type: dict[str, int] = {}
    for kind, _ in sub_reqs:
        by_type[kind] = by_type.get(kind, 0) + 1

    st = dict(s.startup)
    if "instruction_files" in st:
        st["instruction_files"] = [{"file": show_path(f["path"], s.cwd, opt), "type": f["type"],
                                    "chars": f["chars"], "tokens_est": est_tokens(f["chars"])}
                                   for f in st["instruction_files"]]
    findings.sort(key=lambda f: f["weighted"], reverse=True)
    duration = (s.last_ts - s.first_ts).total_seconds() / 60 if s.first_ts and s.last_ts else 0
    # A session that starts by compacting the previous one's full context did not load anything "at start".
    continued = bool(reqs) and any(o < (reqs[1].order if len(reqs) > 1 else float("inf")) for o in comp_orders)
    return {
        "session": sid, "start": s.first_ts.isoformat() if s.first_ts else None,
        "duration_min": round(duration, 1), "models": models, "prompts": s.prompts, "requests": len(reqs),
        "tokens": t, "cache_hit_ratio": round(t["cache_read"] / total_in, 4) if total_in else 0.0,
        "ttl": ttl, "weighted_tokens": round(w_main + w_sub), "weighted_main": round(w_main),
        "usd_list_price": round(usd, 2) if usd_known else None,
        "first_request_context": reqs[0].context if reqs and not continued else None,
        "continued_after_compaction": continued,
        "max_context": max(contexts) if contexts else 0,
        "median_context": int(statistics.median(contexts)) if contexts else 0,
        "compactions": [{k: v for k, v in c.items() if k != "order"} for c in s.compactions],
        "expected_rebuilds": rebuilds, "idle_gaps": gaps, "gaps_survived": survived,
        "largest_tool_results": [{"tool": c.name, "chars": c.result_chars, "tokens_est": est_tokens(c.result_chars),
                                  "file": show_path(c.file, s.cwd, opt) if c.file else None}
                                 for c in largest if c.result_chars],
        "tool_calls": _count(c.name for c in s.tools),
        "repeated_reads": repeated[:opt.top * 2],
        "subagents": {"count": len(sub_reqs), "by_type": by_type, "requests": sum(len(rs) for _, rs in sub_reqs),
                      "weighted_tokens": round(w_sub),
                      "share_of_weighted_tokens": round(w_sub / (w_main + w_sub), 4) if (w_main + w_sub) else 0.0},
        "startup": st,
        "findings": findings,
    }


def _count(items) -> dict[str, int]:
    out: dict[str, int] = {}
    for x in items:
        out[x] = out.get(x, 0) + 1
    return dict(sorted(out.items(), key=lambda kv: -kv[1]))


# -- report -----------------------------------------------------------------------------------------------------
def build_report(paths: list[Path], opt: Options) -> dict:
    sessions = [analyse_session(load_session(p), opt) for p in paths]
    findings = sorted((f for s in sessions for f in s["findings"]), key=lambda f: f["weighted"], reverse=True)
    firsts = [s["first_request_context"] for s in sessions if s["first_request_context"]]
    return {
        "generated_by": "context-budget/session_report.py",
        "sessions": sessions,
        "totals": {
            "sessions": len(sessions), "prompts": sum(s["prompts"] for s in sessions),
            "requests": sum(s["requests"] for s in sessions),
            "weighted_tokens": sum(s["weighted_tokens"] for s in sessions),
            "usd_list_price": round(sum(s["usd_list_price"] or 0 for s in sessions), 2),
            "median_first_request_context": int(statistics.median(firsts)) if firsts else 0,
        },
        "findings": findings,
    }


def _k(n: float | int | None) -> str:
    if n is None:
        return "-"
    n = float(n)
    return f"{n / 1e6:.2f}M" if abs(n) >= 1e6 else f"{n / 1e3:.1f}K" if abs(n) >= 1e3 else f"{n:.0f}"


def render_markdown(rep: dict) -> str:
    t = rep["totals"]
    out = ["# Session token report", "",
           f"{t['sessions']} session(s), {t['prompts']} prompt(s), {t['requests']} API request(s) in the main "
           f"threads; weighted total {_k(t['weighted_tokens'])} input-equivalent tokens"
           + (f" (~${t['usd_list_price']} at API list prices)" if t["usd_list_price"] else "") + ".",
           f"Median context of a session's first request (what is loaded before any work): "
           f"{_k(t['median_first_request_context'])} tokens.", "",
           "Weighted tokens = input + cache reads x read price + cache writes x 1.25 (5 min) or 2 (1 h) + output x 5, "
           "all in units of one uncached input token.", "",
           "| Session | Start | Min | Prompts | Requests | First ctx | Max ctx | Cache hit | TTL | Weighted | "
           "Subagents | Compactions |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for s in rep["sessions"]:
        out.append(f"| `{s['session'][:8]}` | {(s['start'] or '')[:16]} | {s['duration_min']:.0f} | {s['prompts']} | "
                   f"{s['requests']} | {_k(s['first_request_context'])} | {_k(s['max_context'])} | "
                   f"{s['cache_hit_ratio']:.0%} | {s['ttl']} | {_k(s['weighted_tokens'])} | "
                   f"{s['subagents']['count']} ({s['subagents']['share_of_weighted_tokens']:.0%}) | "
                   f"{len(s['compactions'])} |")
    out += ["", "## Findings (ranked by weighted tokens)", ""]
    if not rep["findings"]:
        out.append("None: no cache expiry after idle gaps, no unexplained cache misses, no giant tool results, "
                   "no redundant re-reads, no session that stayed above the large-context threshold.")
    for i, f in enumerate(rep["findings"][:20], 1):
        out.append(f"{i}. **[{f['severity']}] {f['kind']}** `{f['session'][:8]}` - {f['detail']} "
                   f"(~{_k(f['weighted'])} weighted tokens)")
    if len(rep["findings"]) > 20:
        out.append(f"... and {len(rep['findings']) - 20} more in the JSON report.")
    for s in rep["sessions"]:
        out += ["", f"## Session `{s['session']}`", ""]
        tk = s["tokens"]
        out.append(f"Tokens: input {_k(tk['input'])}, cache read {_k(tk['cache_read'])}, cache write "
                   f"{_k(tk['cache_write'])} (1 h: {_k(tk['cw_1h'])}), output {_k(tk['output'])}; models: "
                   f"{', '.join(s['models']) or '-'}; idle gaps over the TTL: {len(s['idle_gaps'])}; gaps over 5 min "
                   f"that kept the cache: {s['gaps_survived']}; compactions: "
                   + (", ".join(f"{c['trigger']} {_k(c['pre_tokens'])}->{_k(c['post_tokens'])}"
                                for c in s["compactions"]) or "none") + ".")
        if s["largest_tool_results"]:
            out.append("Largest tool results: " + "; ".join(
                f"{c['tool']}{' ' + c['file'] if c['file'] else ''} {_k(c['chars'])} chars"
                for c in s["largest_tool_results"]) + ".")
        if s["repeated_reads"]:
            out.append("Read more than once: " + "; ".join(
                f"{r['file']} x{r['reads']} ({r['redundant']} redundant, {r['edits']} edits)"
                for r in s["repeated_reads"]) + ".")
        st = s["startup"]
        parts = []
        if st.get("instruction_files"):
            parts.append("instruction files " + ", ".join(f"{f['file']} ~{_k(f['tokens_est'])}"
                                                          for f in st["instruction_files"]))
        if st.get("skills"):
            parts.append(f"skill listing {st['skills']['count']} skills ~{_k(est_tokens(st['skills']['chars']))}")
        if st.get("mcp_instructions_chars"):
            parts.append("MCP server instructions " + ", ".join(
                f"{k} ~{_k(est_tokens(v))}" for k, v in st["mcp_instructions_chars"].items()))
        if st.get("deferred_mcp_tools"):
            parts.append("deferred MCP tools " + ", ".join(f"{k} {v}" for k, v in st["deferred_mcp_tools"].items()))
        if parts:
            out.append("Loaded at start (measured from the transcript): " + "; ".join(parts) + ".")
        if s["subagents"]["count"]:
            out.append("Subagents: " + ", ".join(f"{k} x{v}" for k, v in s["subagents"]["by_type"].items())
                       + f", {s['subagents']['share_of_weighted_tokens']:.0%} of the weighted tokens.")
    return "\n".join(out) + "\n"


def transcripts_dir(project: str, home: str) -> tuple[Path | None, str]:
    """The project's transcript folder: ~/.claude/projects/<encoded absolute path>. When that folder does not
    exist (the project moved, or this is a copy), the one folder whose name ends with the project folder's own
    encoded name is used instead, and the note says so."""
    base = Path(home) / ".claude" / "projects"
    exact = base / encode_project(os.path.abspath(project))
    if exact.is_dir():
        return exact, ""
    tail = "-" + encode_project(Path(os.path.abspath(project)).name).lower()
    found = sorted(d for d in base.glob("*") if d.is_dir() and d.name.lower().endswith(tail)) if base.is_dir() else []
    if len(found) == 1:
        return found[0], f"no folder {exact.name}; using {found[0].name} (same project folder name)"
    names = ", ".join(d.name for d in found) if found else (
        ", ".join(sorted(d.name for d in base.glob("*") if d.is_dir())[:20]) if base.is_dir() else "none")
    return None, f"no transcript folder {exact}; folders under {base}: {names}. Pass the folder as an argument."


def find_transcripts(targets: list[str], project: str, home: str, last: int) -> list[Path]:
    paths: list[Path] = []
    if not targets:
        folder, note = transcripts_dir(project, home)
        if note:
            print(f"session_report: {note}", file=sys.stderr)
        targets = [str(folder)] if folder else []
    for t in targets:
        p = Path(t)
        if p.is_file() and p.suffix == ".jsonl":
            paths.append(p)
        elif p.is_dir():
            paths += [x for x in p.glob("*.jsonl") if x.is_file()]
    paths = sorted(set(paths), key=lambda x: (x.stat().st_mtime, x.name), reverse=True)
    return paths[:last] if last else paths


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("targets", nargs="*", help="transcript files or folders (default: this project's transcripts)")
    ap.add_argument("--project", default=".", help="project folder whose transcripts to read (default: cwd)")
    ap.add_argument("--home", default=str(Path.home()), help="home folder holding .claude (default: ~)")
    ap.add_argument("--last", type=int, default=10, help="most recent N sessions (0 = all; default 10)")
    ap.add_argument("--json", help="write the full report as JSON to this file")
    ap.add_argument("--md", help="write the Markdown report to this file (default: print it)")
    ap.add_argument("--hash-paths", action="store_true", help="replace file paths with short hashes")
    ap.add_argument("--min-prefix", type=int, default=20000)
    ap.add_argument("--giant-chars", type=int, default=40000)
    ap.add_argument("--large-context", type=int, default=150000)
    a = ap.parse_args(argv)
    paths = find_transcripts(a.targets, a.project, a.home, a.last)
    if not paths:
        print(f"session_report: no transcripts found in {a.targets or 'the project folder'}", file=sys.stderr)
        return 2
    opt = Options(hash_paths=a.hash_paths, min_prefix=a.min_prefix, giant_chars=a.giant_chars,
                  large_context=a.large_context, home=a.home)
    rep = build_report(paths, opt)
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
