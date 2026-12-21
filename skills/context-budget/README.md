# context-budget

**Where do the tokens of your Claude Code sessions go, and which change would save the most?** This skill answers
with evidence instead of tips: two scripts measure what your setup loads into every session and what your session
transcripts show, and the skill turns the findings into changes ranked by tokens saved - or says that nothing needs
to change.

> 🇪🇸 Resumen en español al final.

## Why measure instead of following tips

Claude Code sends the whole context with every request: system prompt and tools, project context (CLAUDE.md files,
memory index), then every message and tool result so far. Prompt caching makes the repeated part cheap - a cache
read costs about a tenth of the input price (a twentieth on Opus 5.5 and Sonnet 5.5) - but only while the prefix is
byte-identical and the cache entry is alive (5 minutes, or 1 hour for the main conversation on a subscription; each
hit restarts the timer). Writing it again costs 1.25x the input price (2x with the 1-hour TTL). So most token waste
is one of a few patterns, and each leaves a trace:

| Pattern | Where it shows | Usual fix |
|---|---|---|
| Something huge in every session (a 3,000-line CLAUDE.md, a memory index past its 200-line / 25 KB limit) | the files | trim; move workflow-specific parts to skills or path-scoped rules |
| MCP tool definitions loaded upfront for servers nobody uses | `.mcp.json`, `~/.claude.json`, settings + transcripts | disable the server for the project, or drop `alwaysLoad` |
| A pause longer than the cache TTL with a large context | transcript: a request that rewrites the whole prefix after the gap | `/compact` or `/clear` before stepping away |
| Giant tool results (a whole log, a verbose test run, a table dump) | transcript: tool result sizes | narrow at the source, or delegate to a subagent |
| The same file read again and again, no edit in between | transcript: Read calls | read the needed range; keep notes |
| A context that stays at hundreds of thousands of tokens | transcript: context size per request | `/clear` between unrelated tasks, `/compact <focus>` at natural breaks |

What does **not** save tokens, and the skill says so: keeping only "the last N tokens" of history (the prefix
changes every turn, so every request becomes a full cache write), disabling caching, switching to a cheaper model
in the middle of a task (each model has its own cache), splitting CLAUDE.md into `@imports` (they load together),
and pruning memory so hard that decisions and their reasons are lost.

Claude Code itself shows part of this: `/usage` has a `Prompt cache (main)` line and recommendations, `/context`
shows what fills the window. This skill adds the history across sessions (which sessions, which gaps, which tool
results, how much went to subagents), the files behind the always-loaded part, works offline on any copy of the
transcripts, and checks its findings before proposing changes.

## The scripts

Python 3.10+, **standard library only**, nothing to install. Both only read; neither changes a file.

### `session_report.py` - what the transcripts show

```bash
python scripts/session_report.py --project <project folder>            # its transcripts under ~/.claude/projects
python scripts/session_report.py <folder or .jsonl files> --last 20 --json report.json --md report.md --hash-paths
```

Per session: prompts, API requests (a response split over several transcript records counts once), input /
cache-read / cache-write / output tokens, cache hit ratio, the TTL in use (`ephemeral_1h` vs `ephemeral_5m` writes),
compactions (auto or manual, tokens before and after), what was loaded at start (instruction files, skill listing,
MCP server instructions, deferred tool names - measured from the transcript's attachments), the largest tool results
(tool, file, size), files read more than once (re-reads with no edit in between and the same range count as
redundant; chunked reads and re-reads after an edit do not), the context size per request, and the subagents' share
(from `<session>/subagents/*.jsonl`). Findings, ranked by **weighted tokens** - input + cache reads x read price +
cache writes x 1.25 (5 min) or 2 (1 h) + output x 5, in units of one uncached input token, so a rewrite and a
re-read can be compared:

| Finding | When |
|---|---|
| `cache-expired-after-idle` | a gap longer than the TTL the previous request used, with a prefix of at least 20K tokens, and the next request did not read it from the cache |
| `cache-miss` | the next request did not read the previous prefix within the TTL: model switch (named), or another cause (tools, MCP servers, plugins, effort, fast mode, images, resume). A compaction is an expected rebuild, not a miss |
| `giant-tool-result` | a tool result of 40,000+ characters (~11K tokens), with how many later requests carried it |
| `repeated-read` | the same file and range read 3+ times with no edit in between |
| `large-context` | 20+ requests and at least half of them above 150K tokens |

A dollar figure at API list prices (cached 2026-11-03) is shown for known models; on a subscription it is not what
you pay, but it is proportional to what counts against the plan.

### `always_loaded.py` - what every session loads

```bash
python scripts/always_loaded.py --project <project folder>
python scripts/always_loaded.py --project . --home ~ --transcripts <folder> --probe-mcp --count-tokens --json al.json
```

It follows Claude Code's documented loading rules: CLAUDE.md, `.claude/CLAUDE.md` and CLAUDE.local.md in the project
folder and every folder above it (not the filesystem root), `~/.claude/CLAUDE.md`, `.claude/rules/*.md` without
`paths:` frontmatter, `@imports` (up to four hops; imports inside code spans are ignored), AGENTS.md when there is no
CLAUDE.md, the first 200 lines or 25 KB of the auto-memory `MEMORY.md`, the name and description of each skill and
agent (bodies load on demand), the MCP servers of `.mcp.json` and `~/.claude.json` (user and local scope) with
whether their tool definitions are **deferred** (tool search, the default: only names and server instructions
load) or **upfront** (`alwaysLoad: true`, `ENABLE_TOOL_SEARCH=false`), servers disabled in settings, and
`SessionStart` / `UserPromptSubmit` hooks (whose output enters the context; not measured). From the latest
transcript it takes what was actually loaded (the skill listing including built-in skills, MCP server instructions,
deferred tool names, including claude.ai connectors and plugin servers that are in no config file), and from the
last 10 transcripts which MCP servers were used.

| Finding | When |
|---|---|
| `instruction-file-large` | a CLAUDE.md-type file over 200 lines or ~5K tokens (high from ~20K) |
| `memory-index-large` | MEMORY.md past 200 lines or 25 KB (the rest is not loaded) or over ~5K tokens |
| `volatile-always-loaded` | a line with a time of day in an always-loaded file, or a hook that rewrites CLAUDE.md / MEMORY.md. Low: CLAUDE.md is read once per session, so it does not break the cache within a session; it only makes each session's project context different |
| `mcp-unused` | a server not used in any of the last 3+ sessions: low when deferred (only names), medium or high when its tools load upfront |
| `mcp-upfront` | a used server loading 20+ tool definitions or ~5K tokens upfront |
| `tool-search-off` | `ENABLE_TOOL_SEARCH=false` with MCP servers configured |
| `skill-description-long` | a skill description over 1,024 characters |

`--probe-mcp` starts each stdio MCP server, asks for its tools (`initialize`, `tools/list`, with pagination) and
stops it - this runs the commands in your MCP configuration, so it is off by default. Without it, the size of
upfront tool definitions is reported as unknown rather than guessed.

### How tokens are estimated

Token counts in the transcripts are exact (they come from the API's `usage`). Sizes of files and tool results are
estimated as **characters / 3.5**. That is a rough figure: on the author's transcripts (Opus 5.5, tool output mixing
Spanish and English, code and Windows paths), the context grew by one token per **~2.2 characters** of tool output
(median of 23 requests that added a single large tool result, interquartile 2.0-2.5; the growth also includes any
notes Claude Code attached in between, so this is a lower bound), so for that kind of content the estimate can be
up to about 1.5x too low; English
prose is closer to 4 characters per token. With `--count-tokens` and an `ANTHROPIC_API_KEY` in the environment,
`always_loaded.py` counts each item's text with Anthropic's `count_tokens` endpoint (`--model`, default
`claude-opus-5-5`) instead, subtracting the count of an empty message; without a key it says so and keeps the
offline estimate. No account is needed for the default.

### Privacy

The reports contain tool names, skill and MCP server names, file paths (relative to the project, `~/…` under the
home folder, only the file name elsewhere), sizes, counts and times - never message text, prompts, tool inputs or
outputs, or commands; the tests check this with a marker string planted in every field. `--hash-paths` replaces file
paths with short hashes. The transcripts are only read.

## A real run

Both scripts, read-only, on the author's own Claude Code project on this machine (9 sessions from 2026-11-19 to
2026-12-21, Opus 5.5 on a subscription; numbers only):

```text
9 sessions, 174 prompts, 1,188 API requests in the main threads; weighted total 158.9M input-equivalent
tokens (~$628 at API list prices). Median context of a session's first request: 32.7K tokens.

Always loaded (project): ~9.6K tokens - skill listing 29 skills ~5.3K, MEMORY.md ~2.2K (41 lines),
agent listing ~1.0K, CLAUDE.md ~0.5K (18 lines), one claude.ai connector (deferred, 8 tool names) ~0.6K.
No always-loaded finding.

Findings:
1. [high] cache-expired-after-idle - 9 gaps longer than the 1 h TTL in one session (longest 6 h) rewrote
   a prefix of up to 718K tokens: 3.8M tokens rewritten, ~7.3M weighted
2. [high] large-context - 383 of 414 requests above 150K tokens (median 450K), ~6.0M weighted
3. [high] large-context - the same in a second long session (median 338K), ~5.7M weighted
4. [high] cache-expired-after-idle - 6 gaps in that session, 2.1M rewritten, ~4.1M weighted
5. [high] cache-expired-after-idle - 4 gaps in a third session, ~0.9M weighted
6. [low]  cache-expired-after-idle - 1 gap, ~0.1M weighted
```

The cache itself works (97-99 % of input tokens read from cache). The setup is lean - nothing to trim there. The
tokens go to two long coordinating sessions: their main threads carry 340-450K tokens per request and are left idle
past the cache lifetime, and 83 % (one session) and 63 % (the other) of their weighted tokens are in subagents -
almost all of it in long-running Opus subagents (a further breakdown with the scripts' functions showed 41 Opus
subagents averaging 85 requests each). The proposed changes - `/compact` at natural breaks and before long pauses,
and a smaller model for well-scoped subagents - were put to the owner; nothing was changed.

## Measured

See [the measured results](#measured-results) below.

## Tested

`python -m unittest` in `scripts/` - **47 tests**, on synthetic transcripts written in Claude Code's JSON Lines
format by [`scripts/synth.py`](scripts/synth.py) (which simulates the cache: a request within the TTL reads the
previous prefix, after a longer gap it writes everything) and fixture projects built in temporary folders: a
response split over several records counted once, prompts vs tool results, unreadable lines, hit ratio, idle gaps
under and over the TTL, small prefixes ignored, a 40-minute pause on the 1-hour TTL kept, compaction as an expected
rebuild, a model switch named as the cause, giant results by size and with the requests that carried them, results
given as block lists, a file read nine times, a re-read after an edit and chunked reads not counted, paths outside the
project shortened and hashable, subagent share, start-up attachments measured, a session continued after a
compaction, the large-context rule, the price weights, the project-folder encoding, a moved project's transcripts
found by folder name; the CLAUDE.md load order (user, ancestors, project, local, unscoped rules, not path-scoped
rules or subfolders), AGENTS.md only without CLAUDE.md, imports up to four hops and not from code spans, a 3,000-line
CLAUDE.md, time stamps and a rewriting hook (and dates without a time left alone), the memory index cut at 200 lines,
skill descriptions without bodies and `.trash` ignored, the measured skill listing, deferred and upfront MCP servers,
a real stdio MCP server probed (40 tools, paginated, started in the project folder), unknown sizes not invented,
tool search off, disabled servers, too few sessions to call a server unused, connectors seen only in transcripts,
local-scope servers, the counting API with a fake endpoint (baseline subtracted, key header), and both command lines -
with a marker string checked never to reach a report.

## Limits

- **Transcripts are Claude Code's internal format**, not a public API; the scripts read the fields observed in
  version 2.1.328 (2026-12) and skip what they do not recognise. A future change can make a figure disappear; it
  should not make one up.
- **Size estimates are rough** (characters / 3.5; see above). Token counts from the transcripts are exact.
- **Causes are inferred.** A cache miss within the TTL is attributed to a model switch when the model changed and
  otherwise listed with the possible causes; the transcript does not say which.
- **What Claude Code adds by itself** (system prompt, built-in tools, environment notes) is outside your control and
  outside `always_loaded.py`'s total; the session report's "first request context" includes it.
- Hook output, plugin MCP servers and the organisation's managed CLAUDE.md are listed or mentioned, not measured.
- Dollar figures use API list prices and are not what a subscription pays.

---

### 🇪🇸 En español

**context-budget** mide en qué se van los tokens de Claude Code en vez de dar consejos genéricos. `always_loaded.py`
calcula lo que se carga en cada sesión antes de trabajar (CLAUDE.md de la carpeta y las superiores, el del usuario,
reglas sin `paths`, imports, el índice MEMORY.md hasta 200 líneas o 25 KB, descripciones de skills y agentes, y los
servidores MCP, distinguiendo si sus herramientas se cargan diferidas —lo normal: solo nombres— o enteras con
`alwaysLoad`) y avisa de lo que sobra. `session_report.py` lee las transcripciones de las sesiones (solo lectura) y
muestra tokens de entrada, lectura y escritura de caché, aciertos de caché, compactaciones, pausas más largas que la
vida de la caché que obligan a reescribir todo el contexto, resultados de herramientas gigantes, ficheros leídos una
y otra vez sin editarlos, contextos que se quedan enormes y cuánto gastan los subagentes; los informes nunca
incluyen el texto de los mensajes. La skill comprueba cada hallazgo, propone cambios ordenados por tokens ahorrados,
dice cuándo usar `/clear`, `/compact` con foco, un subagente o nada, y no toca CLAUDE.md, memoria ni ajustes sin
permiso. También dice lo que no funciona: recortar el historial a "los últimos N tokens" rompe la caché en cada
turno y suele salir más caro que mandarlo todo cacheado.
