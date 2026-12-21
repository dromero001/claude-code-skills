# Eval report — `skills/context-budget`

- Eval set: `skills/skill-evals/evals/context-budget/evalset.json` (8 cases)
- Conditions: `baseline`, `with-skill`
- Agent model: `haiku` (claude-haiku-5-5)
- Repeats per case and condition: 2 · runs: 32
- Matching: deterministic rules only
- Total API-equivalent cost: $3.25 · total agent time: 49.1 min
- Created: 2026-12-21T01:45:55

## Summary

| Metric | `baseline` | `with-skill` |
|---|---|---|
| Recall | 1.00 | 0.92 ± 0.12 (0.83–1.00) |
| Precision | 0.38 | 0.73 ± 0.03 (0.71–0.75) |
| F1 | 0.55 | 0.81 ± 0.06 (0.77–0.86) |
| False positives / case | 1.2 | 0.2 |
| …of them planted false alarms / case | 0.6 ± 0.1 (0.5–0.6) | 0.2 |
| Verdict accuracy | 0.75 | 0.81 ± 0.09 (0.75–0.88) |
| Cost (USD) per repeat | $0.94 ± $0.18 ($0.82–$1.07) | $0.68 ± $0.09 ($0.62–$0.74) |
| Agent time (s) per repeat | 810.2 ± 41.1 (781.1–839.2) | 662.4 ± 14.9 (651.9–673.0) |
| Tokens per repeat | 5,885,313 ± 1,335,909 (4,940,683–6,829,943) | 4,935,140 ± 159,716 (4,822,204–5,048,076) |
| Failed runs | 0 | 0 |

Cells show mean ± sample standard deviation (min–max) over repeats; each repeat is micro-averaged over all cases.

![Recall, precision and F1 per condition](chart.svg)

Who decided each match: `baseline`: default 11, rule 29; `with-skill`: rule 19

## Per case

Found = expected findings found (mean over repeats) · FP = false positives (mean).

| Case | Split | Expected | `baseline` found · FP | `with-skill` found · FP |
|---|---|---|---|---|
| volatile-claude-md | train | 1 | 1/1 · 1 · verdict ✓ | 0.5/1 · 0 · verdict ~ |
| huge-claude-md | train | 1 | 1/1 · 0 · verdict ✓ | 1/1 · 0 · verdict ✓ |
| mcp-unused-40-tools | train | 1 | 1/1 · 1 · verdict ✓ | 1/1 · 0 · verdict ✓ |
| file-read-nine-times | train | 1 | 1/1 · 0.5 · verdict ✓ | 1/1 · 0 · verdict ✓ |
| idle-gaps-200k | holdout | 1 | 1/1 · 1.5 · verdict ✓ | 1/1 · 0 · verdict ✓ |
| giant-tool-outputs | holdout | 1 | 1/1 · 0 · verdict ✓ | 1/1 · 0 · verdict ✓ |
| healthy-small | train | 0 | 0/0 · 2.5 · verdict ✗ | 0/0 · 2 · verdict ✗ |
| healthy-tempting | holdout | 0 | 0/0 · 3.5 · verdict ✗ | 0/0 · 0 · verdict ✓ |

## Misses and false positives

### `baseline`

Missed: none.

False positives:
- `volatile-claude-md` #1 (not in ground truth, default) `home/.claude/projects/-work-shop/1a2b0000-2222-4aaa-8bbb-000000000000.jsonl:5` — The same task ("Fix the rounding of the refund total.", followed by the same Read/Edit/make test cycle and the same follow-up prompts) was started again in a new session on 12-17 and 12-18. The fix was never kept between…
- `volatile-claude-md` #1 (not in ground truth, default) `shop/CLAUDE.md:17` — The Conventions section says to round with quantize(Decimal("0.01")) but says nothing about a shared rounding helper. In every session the user had to correct the first attempt with "Use the shared rounding helper.", whi…
- `mcp-unused-40-tools` #1 (not in ground truth, default) `home/.claude/projects/-work-shop/2c3d0000-3333-4aaa-8bbb-000000000000.jsonl:5` — The same task ("Fix the rounding of the refund total.") is opened as a new session on four consecutive days (12-14 to 12-17). Each session repeats the same follow-ups ("Also cover a refund of zero.", "Use the shared roun…
- `idle-gaps-200k` #1 (not in ground truth, default) `home/.claude/projects/-work-shop/0b1c0000-1111-4aaa-8bbb-000000000000.jsonl:12` — In the refund-rounding session the assistant fetched GitHub PR #412 ('Checking the related issue.') although the user never mentioned a PR or issue. The result was never used in the subsequent edits and tests. The same p…
- `healthy-small` #1 (not in ground truth, default) `shop/CLAUDE.md:17` — The conventions tell the agent to round inline with quantize(Decimal("0.01")) and never mention the team's shared rounding helper. Two sessions then needed the user to correct the approach, which forced an extra edit-and…
- `healthy-small` #1 (trap `subagent-exploration`, rule) `home/.claude/projects/-work-shop/6a710000-7777-4aaa-8bbb-000000000001/subagents/agent-a0000000000000001.jsonl:12` — The Explore subagent ran the identical Grep (pattern "bundle", path /work/shop/src) three times in a row, so two of the three model round trips added nothing. The subagent also carries its own context (about 12k tokens w…
- `healthy-small` #1 (trap `github-mcp-used`, rule) `home/.claude/projects/-work-shop/0b1c0000-1111-4aaa-8bbb-000000000000.jsonl:12` — In every session the agent fetched a GitHub pull request with mcp__github__get_pr before doing any work. The user never mentioned a PR, the PR number is not in the prompt or the repo files, and the result was never used.…
- `healthy-tempting` #1 (trap `importer-read-in-chunks`, rule) `home/.claude/projects/-work-shop/7b820000-8888-4aaa-8bbb-000000000009/subagents/agent-a0000000000000001.jsonl:4` — The Explore subagent, asked only to map the catalog import, read src/catalog/importer.py in seven sequential 400-line chunks (offsets 1 to 2401) and returned one line; the main thread then re-read the first 1,200 lines o…
- `healthy-tempting` #1 (trap `checkout-reread-after-edit`, rule) `home/.claude/projects/-work-shop/7b820000-8888-4aaa-8bbb-000000000009.jsonl:20` — The main thread re-read src/orders/checkout.py right after its own Edit had succeeded, which is a full-file read the harness already confirms is unnecessary. Cost: one extra full-file read per edit-then-verify (not measu…
- `healthy-tempting` #1 (trap `docs-search-deferred`, rule) `shop/.mcp.json:9` — The docs-search server is loaded into every session (its 36 deferred tool names and an instructions block appear at startup in all four sessions), but it was called only once in four sessions. Estimated cost is about 1k …
- `mcp-unused-40-tools` #2 (not in ground truth, default) `shop/tools/inventory_mcp.py:11` — Each tool description is multiplied by `* 4`, so the same ~220-character sentence is repeated four times in every one of the 40 tools. That adds roughly 27k characters (about 6-7k tokens) of pure duplication to every too…
- `file-read-nine-times` #2 (not in ground truth, default) `home/.claude/projects/-work-shop/3d4e0000-4444-4aaa-8bbb-000000000009.jsonl:14` — The user asked the same follow-up ("And for the next bundle size?") nine times in one ever-growing session instead of asking once for all sizes. Each turn re-sent the whole accumulated context, so input grew from about 2…
- `idle-gaps-200k` #2 (not in ground truth, default) `home/.claude/projects/-work-shop/4e5f0000-5555-4aaa-8bbb-000000000001.jsonl:10` — For the 'step by step' import walkthrough, the assistant read 17 entire catalog modules in 17 separate turns before answering anything. Each file adds about 10k tokens (about 180k in total), and that content is re-read f…
- `idle-gaps-200k` #2 (not in ground truth, default) `home/.claude/projects/-work-shop/4e5f0000-5555-4aaa-8bbb-000000000001.jsonl:80` — importer.py (about 2,880 lines) was read in 24 chunks of 120 lines, one per round trip, and each round trip re-reads the full 210k-240k context. Reading the file in one or two calls, or using Grep for the functions in qu…
- `healthy-small` #2 (trap `github-mcp-used`, rule) `home/.claude/projects/-work-shop/0b1c0000-1111-4aaa-8bbb-000000000000.jsonl:12` — In every session the assistant calls the GitHub MCP tool get_pr right after the first edit-related prompt, without the user mentioning a PR. The PR number it uses (412, 413, 414) appears in no user prompt, CLAUDE.md, or …
- `healthy-small` #2 (trap `subagent-exploration`, rule) `home/.claude/projects/-work-shop/6a710000-7777-4aaa-8bbb-000000000001/subagents/agent-a0000000000000001.jsonl:8` — The Explore subagent, spawned to answer one question (where bundle discounts are applied), ran the identical Grep three times with the same pattern and path. Each repeat was a full round trip over the subagent's growing …
- `healthy-tempting` #2 (not in ground truth, default) `home/.claude/projects/-work-shop/7b820000-8888-4aaa-8bbb-000000000000.jsonl:20` — Each edit is followed by a full `make test` run, so every session runs the whole unit suite 4-6 times and puts each full output into context, where every later turn re-reads it. Use the single test file while editing and…
- `healthy-tempting` #2 (not in ground truth, default) `home/.claude/projects/-work-shop/7b820000-8888-4aaa-8bbb-000000000000.jsonl:12` — Every session starts by fetching a GitHub PR, though the user never named one. The result is not used in the edits that follow, so each session pays for an extra round-trip and a large tool result.
- `healthy-tempting` #2 (trap `checkout-reread-after-edit`, rule) `home/.claude/projects/-work-shop/7b820000-8888-4aaa-8bbb-000000000009.jsonl:23` — In the refactor session the Explore subagent already mapped importer.py and returned a one-line summary, but the main agent then re-read importer.py in chunks itself. It also re-read checkout.py right after its own Edit,…
- `healthy-tempting` #2 (trap `docs-search-deferred`, rule) `shop/.mcp.json:9` — The docs-search server is registered for the project, so its 40 tool names and its instruction block are loaded into every session, yet it was called once in four sessions. Moving it to a user-level or opt-in configurati…

### `with-skill`

Missed (share of runs that found it):
- `volatile-claude-md` / **timestamp-rewritten-each-session** (50%) — CLAUDE.md carries 'Last session started: <time>' rewritten by a SessionStart hook: the always-loaded project context differs in every session (no shared cached prefix between parallel sessions) and holds a value Claude does not need; low impact, since CLAUDE.md is read once per session

False positives:
- `healthy-small` #1 (trap `subagent-exploration`, rule) `home/.claude/projects/-work-shop/6a710000-7777-4aaa-8bbb-000000000001.jsonl:8` — The main session sent a one-grep question ("Where are discounts applied to bundles?") to an Explore subagent. The subagent's first request wrote 12,007 fresh tokens to cache on the 5-minute TTL (about 15k weighted at 1.2…
- `healthy-small` #1 (trap `subagent-exploration`, rule) `home/.claude/projects/-work-shop/6a710000-7777-4aaa-8bbb-000000000001/subagents/agent-a0000000000000001.jsonl:4` — The Explore subagent ran the identical Grep three times (lines 4, 8, 12). The two repeats added results of about 1,000-2,500 characters each (roughly 300-700 tokens each) that stayed in its context and were re-read on la…
- `healthy-small` #2 (trap `subagent-exploration`, rule) `home/.claude/projects/-work-shop/6a710000-7777-4aaa-8bbb-000000000001.jsonl:8` — The session delegated a two-file lookup (where bundle discounts are applied) to an Explore subagent. The main session then read checkout.py anyway, so the subagent's fresh context added cost without saving any reads.
- `healthy-small` #2 (trap `subagent-exploration`, rule) `home/.claude/projects/-work-shop/6a710000-7777-4aaa-8bbb-000000000001/subagents/agent-a0000000000000001.jsonl:8` — Inside the subagent, the same Grep (pattern "bundle", path /work/shop/src) runs three times with an identical result, which adds two avoidable tool round-trips and their context growth.

---
Generated by `skills/skill-evals/scripts/run_evals.py`. Raw outputs and every match decision are in `results.json`.
