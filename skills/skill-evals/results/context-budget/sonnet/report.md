# Eval report — `skills/context-budget`

- Eval set: `skills/skill-evals/evals/context-budget/evalset.json` (8 cases)
- Conditions: `baseline`, `with-skill`
- Agent model: `sonnet` (claude-sonnet-5-5)
- Repeats per case and condition: 2 · runs: 32
- Matching: deterministic rules only
- Total API-equivalent cost: $5.97 · total agent time: 15.5 min
- Created: 2026-12-21T01:20:57

## Summary

| Metric | `baseline` | `with-skill` |
|---|---|---|
| Recall | 0.92 ± 0.12 (0.83–1.00) | 1.00 |
| Precision | 0.56 ± 0.15 (0.45–0.67) | 1.00 |
| F1 | 0.69 ± 0.15 (0.59–0.80) | 1.00 |
| False positives / case | 0.6 ± 0.3 (0.4–0.8) | 0.0 |
| …of them planted false alarms / case | 0.3 ± 0.3 (0.1–0.5) | 0.0 |
| Verdict accuracy | 0.81 ± 0.09 (0.75–0.88) | 1.00 |
| Cost (USD) per repeat | $2.53 ± $0.30 ($2.32–$2.75) | $0.45 ± $0.03 ($0.43–$0.47) |
| Agent time (s) per repeat | 358.5 ± 16.5 (346.8–370.1) | 105.5 ± 11.6 (97.3–113.7) |
| Tokens per repeat | 2,493,388 ± 417,905 (2,197,884–2,788,891) | 396,750 ± 71,902 (345,907–447,592) |
| Failed runs | 0 | 0 |

Cells show mean ± sample standard deviation (min–max) over repeats; each repeat is micro-averaged over all cases.

![Recall, precision and F1 per condition](chart.svg)

Who decided each match: `baseline`: default 4, rule 22; `with-skill`: rule 13

## Per case

Found = expected findings found (mean over repeats) · FP = false positives (mean).

| Case | Split | Expected | `baseline` found · FP | `with-skill` found · FP |
|---|---|---|---|---|
| volatile-claude-md | train | 1 | 1/1 · 0 · verdict ✓ | 1/1 · 0 · verdict ✓ |
| huge-claude-md | train | 1 | 1/1 · 0 · verdict ✓ | 1/1 · 0 · verdict ✓ |
| mcp-unused-40-tools | train | 1 | 1/1 · 1 · verdict ✓ | 1/1 · 0 · verdict ✓ |
| file-read-nine-times | train | 1 | 0.5/1 · 1 · verdict ✓ | 1/1 · 0 · verdict ✓ |
| idle-gaps-200k | holdout | 1 | 1/1 · 0 · verdict ✓ | 1/1 · 0 · verdict ✓ |
| giant-tool-outputs | holdout | 1 | 1/1 · 0 · verdict ✓ | 1/1 · 0 · verdict ✓ |
| healthy-small | train | 0 | 0/0 · 0.5 · verdict ~ | 0/0 · 0 · verdict ✓ |
| healthy-tempting | holdout | 0 | 0/0 · 2 · verdict ✗ | 0/0 · 0 · verdict ✓ |

## Misses and false positives

### `baseline`

Missed (share of runs that found it):
- `file-read-nine-times` / **rules-read-9-times** (50%) — one session reads src/pricing/rules.py (~37K characters) 9 times with no edit in between: 8 extra copies (~85K tokens) stay in the context and are re-read by every later request

False positives:
- `mcp-unused-40-tools` #1 (not in ground truth, default) `home/.claude/projects/-work-shop/2c3d0000-3333-4aaa-8bbb-000000000000.jsonl:16` — Each of the 4 sessions repeats the same pattern: 5 Edit of checkout.py, then `make test`, cycles with no re-reading in between, and it only reports 'tests pass' at the end. Each cycle adds context that is re-read on late…
- `file-read-nine-times` #1 (not in ground truth, default) `home/.claude/projects/-work-shop/3d4e0000-4444-4aaa-8bbb-000000000009.jsonl:12` — The session about bundle discounts runs nine broad `Grep` calls (`rule_0` to `rule_8`) over all of `/work/shop/src`. Each returns about 10.8k tokens, roughly 97k tokens in total. Those results stay in context, and the se…
- `healthy-small` #1 (trap `subagent-exploration`, rule) `home/.claude/projects/-work-shop/6a710000-7777-4aaa-8bbb-000000000001/subagents/agent-a0000000000000001.jsonl:12` — The Explore subagent ran the identical Grep (pattern "bundle", path /work/shop/src) three times in a row. Each run returned the same result, and the agent made no progress between them. The two repeats cost about 2 × (59…
- `healthy-tempting` #1 (trap `pause-within-1h-ttl`, rule) `home/.claude/projects/-work-shop/7b820000-8888-4aaa-8bbb-000000000009.jsonl:8` — An Explore subagent read the whole catalog/importer.py (7 chunks of 400 lines, about 34k tokens of reads). It returned a one-line summary. The main session then read importer.py again in 3 chunks (about 14k tokens) and i…
- `healthy-tempting` #1 (trap `importer-read-in-chunks`, rule) `shop/src/catalog/importer.py` — importer.py is about 2,200 lines (the subagent read through offset 2401). Any task touching it costs roughly 30k+ tokens of reads. Splitting it by phase, which the refactor task asks for, would let sessions read only the…
- `healthy-tempting` #1 (trap `pause-within-1h-ttl`, rule) `home/.claude/projects/-work-shop/7b820000-8888-4aaa-8bbb-000000000009.jsonl:44` — One session was reused for two unrelated tasks (the catalog import refactor, then the coupon case-insensitivity fix). It also sat idle through a 40-minute lunch. After a compaction the whole 22k prefix had to be rebuilt.…
- `mcp-unused-40-tools` #2 (not in ground truth, default) `shop/tools/inventory_mcp.py:9` — Every tool description is a sentence block multiplied by 4 (`* 4`), so it repeats the same text four times. The 40 tools also share one near-identical schema, which makes the definitions much larger than they need to be.
- `file-read-nine-times` #2 (not in ground truth, default) `home/.claude/projects/-work-shop/0b1c0000-1111-4aaa-8bbb-000000000000.jsonl` — Sessions 0b1c0000 and 0b1c0001 are small, about 30k context. Each starts with an uncached 24k-token prefix, a one-time cost. I found no meaningful waste in them: the tool outputs are modest and each task is a short loop …
- `healthy-tempting` #2 (trap `importer-read-in-chunks`, rule) `home/.claude/projects/-work-shop/7b820000-8888-4aaa-8bbb-000000000009.jsonl:23` — The main session delegated mapping of the catalog import to an Explore subagent, then read the same 2600-line importer.py itself in 400-line chunks. The subagent had already read the whole file in about 7 chunks of about…

### `with-skill`

Missed: none.

False positives: none.

---
Generated by `skills/skill-evals/scripts/run_evals.py`. Raw outputs and every match decision are in `results.json`.
