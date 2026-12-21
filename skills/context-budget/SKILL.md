---
name: context-budget
description: Find where a Claude Code setup and its sessions spend tokens, with evidence - measure what loads in every session (CLAUDE.md files and their imports, the memory index, skill and agent listings, MCP tool definitions, start-up hooks) and what the session transcripts show (cache hit ratio, cache rebuilt after idle gaps or model switches, giant tool results, files read again without an edit, contexts that stay huge, subagent share) - then propose concrete changes ranked by tokens saved, and when to /clear, /compact, delegate or do nothing. Use when sessions feel slow or expensive, when usage limits run out early, before a long task, as monthly hygiene, or when the user asks how to save tokens, cache better or keep context small. Never edits CLAUDE.md, memory or settings without asking.
---

# Context budget

Every request Claude Code sends carries the whole context again: system prompt and tools, project context
(CLAUDE.md files, memory index), then every message and tool result so far. Prompt caching makes the repeated part
cheap, not free, and only while the prefix is byte-identical and still alive. So tokens are lost in a few known
ways, and each one leaves a trace in the setup or in the session transcripts. **Measure first; advise second.**

## 1. Collect the evidence

Run both scripts - each as a command of its own, with the scripts' full path (no `cd … &&`, no shell variables):

```bash
python <this skill>/scripts/always_loaded.py --project <project folder>
python <this skill>/scripts/session_report.py --project <project folder>
```

- `always_loaded.py` lists what enters every session before any work, with token estimates (characters / 3.5,
  offline; `--count-tokens` uses Anthropic's counting endpoint when `ANTHROPIC_API_KEY` is set), and flags
  oversized instruction files, an oversized memory index, time stamps in always-loaded files, MCP servers that
  are unused or load their tools upfront. `--probe-mcp` starts stdio MCP servers to list their tools (it runs the
  configured commands - ask first).
- `session_report.py` reads the last sessions' transcripts (`~/.claude/projects/<project>/*.jsonl`, default the
  last 10): tokens by kind, cache hit ratio, cache rebuilt after an idle gap longer than the TTL or for another
  cause, compactions, the largest tool results, files re-read without an edit in between, how large the context
  stays, what was loaded at start (measured), and the subagents' share. Weighted tokens put everything in units of
  one uncached input token, so findings can be compared.
- Transcripts or home folder elsewhere: pass them (`--home`, `--transcripts` for `always_loaded.py`; a folder or
  `.jsonl` files as arguments for `session_report.py`). The reports hold names, paths, sizes and counts, never
  message text; `--hash-paths` hides file paths too.

Then **check each script finding against the evidence** - open the file it names, look at the numbers - before
you repeat it. A script finding is a lead, not a verdict; a finding with no script behind it needs its own evidence
(a line of the file, a figure from the report).

## 2. Know what actually costs (and what does not)

- **Cache prices** (API list): a cache read costs about 0.1x the input price (0.05x on Opus 5.5 and Sonnet 5.5);
  writing costs 1.25x (5-minute TTL) or 2x (1-hour TTL). Output costs 5x input on current models.
- **TTL.** Each cache hit restarts the timer. Claude Code uses a 1-hour TTL for the main conversation on a
  subscription within its plan and 5 minutes otherwise (API key, cloud providers, usage credits); subagents get 5
  minutes. The transcript shows which: `ephemeral_1h_input_tokens` vs `ephemeral_5m_input_tokens`.
  A pause longer than the TTL makes the next request rewrite the whole prefix.
- **What rebuilds the cache:** switching model, changing effort (on older models), fast mode, connecting or
  removing an MCP server when tools load upfront, enabling or disabling a plugin with MCP servers, denying a whole
  tool, compaction, dropping old images, upgrading Claude Code. **What does not:** editing files, editing CLAUDE.md
  mid-session (it is read at session start; `/clear` or `/compact` reloads it), changing permission mode or output
  style, invoking skills, spawning subagents, `/rewind`.
- **Always loaded:** CLAUDE.md files from the project folder upwards plus `~/.claude/CLAUDE.md` and unscoped
  rules (`@imports` load with them - splitting into imports does not reduce the cost); the first 200 lines or 25 KB
  of `MEMORY.md`; the name and description of every skill and agent (bodies load on demand); MCP **tool names and
  server instructions** - tool definitions are deferred by default (tool search) unless a server sets
  `alwaysLoad: true`, `ENABLE_TOOL_SEARCH=false` is set, or the model or provider cannot defer them. Documented
  target for CLAUDE.md: under 200 lines.
- **What does not work:** keeping only "the last N tokens" of history (the prefix changes every turn, so every
  request is a full cache write - usually dearer than sending everything cached); disabling caching; switching to a
  cheaper model mid-task (the switch rebuilds the cache); pruning memory or CLAUDE.md so hard that decisions and
  their reasons are lost (the next session rediscovers them, at a higher price); moving text into `@imports`.

## 3. Decide what to do

For the habits found in the transcripts:

| Situation | Do |
|---|---|
| Next task is unrelated to the current one | `/clear` (costs nothing; the old context stops being re-read on every request) |
| Same task continues, context large, much of it obsolete (exploration, logs, dead ends) | `/compact <what to keep>` at a natural break, e.g. `/compact keep the failing test, the decisions and the files changed; drop the exploration` |
| Went down a wrong path | `/rewind` to before it (truncates to a prefix already cached) |
| About to step away longer than the TTL with a large context | finish the step and `/compact` or `/clear` first, or come back within the TTL; on the API, `promptCacheTtl: "1h"` only pays when pauses of 5-60 minutes are common |
| Reading-heavy side work (search many files, read logs, fetch docs, run a long test suite) | delegate to a subagent with a precise question; only its summary enters the main context. A subagent has its own cache and loads the project context again, so do not delegate a two-file lookup |
| A file read again and again | read the part you need (`offset`/`limit`, grep first), or keep notes of what matters from it |
| Huge tool output (full logs, `cat` of big files, verbose test runs) | narrow it at the source (`tail`, `grep`, `--quiet`, a filtering hook) |
| Long task with clear phases | split it: one session per phase, a short handoff note between them |
| Simple sub-task | a smaller model or lower effort for that subagent - set it when the subagent starts, not by switching the main session mid-task |
| The numbers are fine (high hit ratio, no rebuilds, small always-loaded set) | **nothing** - say so; changing a healthy setup costs a cache rebuild and gains little |

For the setup: shorten or split oversized CLAUDE.md files (move workflow-specific parts into skills or
path-scoped rules), keep the memory index to one line per topic, disable MCP servers a project never uses (`/mcp`),
remove `alwaysLoad` from servers whose tools are rarely needed, and take time stamps out of always-loaded files.

## 4. Report, then ask

```markdown
# Context budget - <project>

Always loaded: ~<n> tokens per session (<biggest items>). Sessions read: <n>; weighted tokens <n>; cache hit <n>%.

## Proposed changes (ranked by tokens saved per session)
1. **[high] <what>** - <file or habit>: <evidence: numbers from the reports>. Saves ~<n> tokens per session /
   ~<n> weighted per week. Change: <the concrete edit or habit>. Risk: <what could be lost>.
2. ...

## Fine as it is
<what looks suspicious but is not, and why: a deferred MCP server, a re-read after an edit, a gap within a 1 h TTL>

## Verdict
HEALTHY · or · WASTE (<n> changes worth making)
```

- Rank by tokens saved per session (or per week, for habits), not by how easy the change is. Say where the number
  is an estimate.
- **Do not edit CLAUDE.md, memory files, settings or MCP configuration unless the user asks** - propose the exact
  change and wait. When asked to edit memory, keep every decision and its reason; shorten the wording, not the
  content.
- One finding per root cause, at the file that causes it (the CLAUDE.md, `.mcp.json`, `MEMORY.md`, the settings
  file) or at the transcript for a habit.
- Write the report in the user's language.

## Red flags

- Advice with no number behind it ("CLAUDE.md seems long") when the scripts give the number.
- Calling an MCP server expensive without checking whether its tools are deferred.
- Treating every pause as a cache miss without checking the TTL the transcript shows.
- Flagging a re-read after an edit, or a big file read in chunks, as waste.
- Recommending truncation of history, disabling the cache or switching models mid-task to "save tokens".
- Finding something wrong in a healthy setup because a report was expected.
