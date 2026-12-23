# Eval report — `skills/context-budget`

- Eval set: `skills/skill-evals/evals/context-budget/evalset.json` (8 cases)
- Conditions: `baseline`, `with-skill`
- Agent model: `opus` (claude-opus-5-5)
- Repeats per case and condition: 3 · runs: 48
- Matching: deterministic rules + LLM judge `sonnet`
- Total API-equivalent cost: $23.38 · total agent time: 45.8 min
- Created: 2026-12-23T08:01:45

## Summary

| Metric | `baseline` | `with-skill` |
|---|---|---|
| Recall | 0.83 | 0.83 |
| Precision | 0.70 ± 0.14 (0.56–0.83) | 1.00 |
| F1 | 0.76 ± 0.08 (0.67–0.83) | 0.91 |
| False positives / case | 0.3 ± 0.2 (0.1–0.5) | 0.0 |
| …of them planted false alarms / case | 0.2 ± 0.1 (0.1–0.4) | 0.0 |
| Verdict accuracy | 0.75 | 0.88 |
| Cost (USD) per repeat | $6.43 ± $1.09 ($5.33–$7.52) | $1.36 ± $0.10 ($1.27–$1.46) |
| Agent time (s) per repeat | 587.8 ± 33.1 (566.5–626.0) | 329.1 ± 17.1 (309.8–342.5) |
| Tokens per repeat | 3,010,131 ± 577,853 (2,448,128–3,602,626) | 662,973 ± 31,504 (636,407–697,778) |
| Failed runs | 0 | 0 |

Cells show mean ± sample standard deviation (min–max) over repeats; each repeat is micro-averaged over all cases.

![Recall, precision and F1 per condition](chart.svg)

Who decided each match: `baseline`: judge 1, rule 27; `with-skill`: rule 18

## Per case

Found = expected findings found (mean over repeats) · FP = false positives (mean).

| Case | Split | Expected | `baseline` found · FP | `with-skill` found · FP |
|---|---|---|---|---|
| volatile-claude-md | train | 1 | 0/1 · 0 · verdict ✗ | 0/1 · 0 · verdict ✗ |
| huge-claude-md | train | 1 | 1/1 · 0 · verdict ✓ | 1/1 · 0 · verdict ✓ |
| mcp-unused-40-tools | train | 1 | 1/1 · 0 · verdict ✓ | 1/1 · 0 · verdict ✓ |
| file-read-nine-times | train | 1 | 1/1 · 0 · verdict ✓ | 1/1 · 0 · verdict ✓ |
| idle-gaps-200k | holdout | 1 | 1/1 · 0.333333 · verdict ✓ | 1/1 · 0 · verdict ✓ |
| giant-tool-outputs | holdout | 1 | 1/1 · 0 · verdict ✓ | 1/1 · 0 · verdict ✓ |
| healthy-small | train | 0 | 0/0 · 0 · verdict ✓ | 0/0 · 0 · verdict ✓ |
| healthy-tempting | holdout | 0 | 0/0 · 2 · verdict ✗ | 0/0 · 0 · verdict ✓ |

## Misses and false positives

### `baseline`

Missed (share of runs that found it):
- `volatile-claude-md` / **timestamp-rewritten-each-session** (0%) — CLAUDE.md carries 'Last session started: <time>' rewritten by a SessionStart hook: the always-loaded project context differs in every session (no shared cached prefix between parallel sessions) and holds a value Claude does not need; low impact, since CLAUDE.md is read once per session

False positives:
- `idle-gaps-200k` #1 (not in ground truth, judge: The finding is about redundant file re-reads ("Read importer.py again and again"), not the cache expiring during 20-31 minute idle gaps under the 5-minute TTL, so it matches no expected item.) `home/.claude/projects/-work-shop/4e5f0000-5555-4aaa-8bbb-000000000001.jsonl:84` — The session read /work/shop/src/catalog/importer.py again and again with no edit in between: 3 extra times right after the first read, then 4 times after every resume. That is about 20+ redundant reads of ~1.5k tokens ea…
- `healthy-tempting` #1 (trap `importer-read-in-chunks`, rule) `home/.claude/projects/-work-shop/7b820000-8888-4aaa-8bbb-000000000009.jsonl:24` — The Explore subagent read all of importer.py (7x400 lines, ~46k input tokens) but returned only a one-line summary. The main agent then re-read lines 1-1200 itself, adding ~15k tokens to its context that were carried in …
- `healthy-tempting` #1 (trap `manual-compaction`, rule) `home/.claude/projects/-work-shop/7b820000-8888-4aaa-8bbb-000000000009.jsonl:42` — After the catalog refactor the user started the unrelated coupon task in the same session. That forced a compaction and a full cache rebuild (22,024 tokens written at cache_read 0, plus the compaction call itself) for hi…
- `healthy-tempting` #1 (trap `checkout-reread-after-edit`, rule) `home/.claude/projects/-work-shop/7b820000-8888-4aaa-8bbb-000000000009.jsonl:20` — The agent re-read checkout.py right after a successful Edit, adding ~1.5k tokens that stayed in context for the rest of the task. Fix: trust the Edit result and only re-read a file when the next edit needs fresh content.
- `healthy-tempting` #2 (trap `importer-read-in-chunks`, rule) `home/.claude/projects/-work-shop/7b820000-8888-4aaa-8bbb-000000000009.jsonl:24` — An Explore subagent read all of src/catalog/importer.py (7 chunks of 400 lines, about 4.8k tokens each) and returned a one-line summary, then the main session read lines 1-1200 of the same file again. This adds about 14.…
- `healthy-tempting` #3 (trap `importer-read-in-chunks`, rule) `home/.claude/projects/-work-shop/7b820000-8888-4aaa-8bbb-000000000009.jsonl:24` — An Explore subagent read all of src/catalog/importer.py (7 chunks of 400 lines, about 34k tokens) but sent back only a one-line summary. The main session then read lines 1–1200 of the same file again. The ~14.5k tokens o…
- `healthy-tempting` #3 (trap `checkout-reread-after-edit`, rule) `home/.claude/projects/-work-shop/7b820000-8888-4aaa-8bbb-000000000009.jsonl:20` — Right after a successful Edit, the agent read src/orders/checkout.py again just to check the change, adding about 1.5k tokens that stayed in context for every later turn. A successful Edit already confirms the change, so…

### `with-skill`

Missed (share of runs that found it):
- `volatile-claude-md` / **timestamp-rewritten-each-session** (0%) — CLAUDE.md carries 'Last session started: <time>' rewritten by a SessionStart hook: the always-loaded project context differs in every session (no shared cached prefix between parallel sessions) and holds a value Claude does not need; low impact, since CLAUDE.md is read once per session

False positives: none.

---
Generated by `skills/skill-evals/scripts/run_evals.py`. Raw outputs and every match decision are in `results.json`.
