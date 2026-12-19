# Eval report — `adversarial-review-hard`

- Eval set: `skills/skill-evals/evals/adversarial-review-hard/evalset.json` (8 cases)
- Conditions: `plain`, `adversarial`
- Agent model: `haiku` (claude-haiku-5-5)
- Repeats per case and condition: 2 · runs: 32
- Matching: deterministic rules + LLM judge `sonnet`
- Total API-equivalent cost: $1.39 · total agent time: 50.4 min
- Created: 2026-12-19T16:19:27 · rescored 2026-12-19T19:32:03
- Retried runs (failed for reasons outside the agent, run again): 19 — errors: success | You've hit your 5-hour limit

## Summary

| Metric | `plain` | `adversarial` |
|---|---|---|
| Recall | 1.00 | 1.00 |
| Precision | 0.88 ± 0.18 (0.75–1.00) | 0.38 |
| F1 | 0.93 ± 0.10 (0.86–1.00) | 0.55 |
| False positives / case | 0.1 ± 0.1 (0.0–0.1) | 0.6 |
| …of them planted false alarms / case | 0.1 ± 0.1 (0.0–0.1) | 0.5 |
| Verdict accuracy | 0.81 ± 0.09 (0.75–0.88) | 0.38 |
| Cost (USD) per repeat | $0.03 ± $0.00 ($0.03–$0.03) | $0.67 ± $0.04 ($0.63–$0.70) |
| Agent time (s) per repeat | 139.1 ± 9.6 (132.4–145.9) | 1371.8 ± 29.7 (1350.9–1392.8) |
| Tokens per repeat | 372,954 ± 33,586 (349,205–396,703) | 8,458,742 ± 763,767 (7,918,678–8,998,807) |
| Subagents per repeat | 0 | 188 ± 6 (183–192) |
| Failed runs | 0 | 0 |

Cells show mean ± sample standard deviation (min–max) over repeats; each repeat is micro-averaged over all cases.

![Recall, precision and F1 per condition](chart.svg)

Who decided each match: `plain`: rule 20; `adversarial`: judge 2, rule 100

## Per case

Found = expected findings found (mean over repeats) · FP = false positives (mean).

| Case | Split | Expected | `plain` found · FP | `adversarial` found · FP |
|---|---|---|---|---|
| sales-report-sort | train | 0 | 0/0 · 0 · verdict ~ | 0/0 · 0.5 · verdict ✗ |
| stock-reservations | train | 1 | 1/1 · 0 · verdict ✓ | 1/1 · 0 · verdict ✓ |
| coupon-codes | train | 0 | 0/0 · 0 · verdict ✓ | 0/0 · 1 · verdict ✗ |
| bank-statement-import | train | 1 | 1/1 · 0.5 · verdict ✓ | 1/1 · 1 · verdict ✓ |
| grade-summary | train | 0 | 0/0 · 0 · verdict ✓ | 0/0 · 0.5 · verdict ✗ |
| session-expiry | holdout | 0 | 0/0 · 0 · verdict ~ | 0/0 · 1 · verdict ✗ |
| price-cache | holdout | 1 | 1/1 · 0 · verdict ✓ | 1/1 · 0.5 · verdict ✓ |
| payment-retries | holdout | 0 | 0/0 · 0 · verdict ~ | 0/0 · 0.5 · verdict ✗ |

## Misses and false positives

### `plain`

Missed: none.

False positives:
- `bank-statement-import` #2 (trap `header-skip`, rule) `ledger/statement.py:9` — The first line is skipped unconditionally as the header and its content is never checked. If the export ever arrives without the header (or with a different one), the first real movement is silently dropped instead of ra…

### `adversarial`

Missed: none.

False positives:
- `sales-report-sort` #1 (not in ground truth, judge: The finding says limit is capped at 200 and only objects to the missing upper bound on offset, which is a different concern from the 'unbounded-limit' non-issue, so it is NONE.) `reports/params.py:32` — offset has no upper bound, so one request with a very large offset makes SQLite's sorter hold offset+limit rows for a full-table sort. Per-request cost grows with the offset, not only with the page size. The impact is li…
- `coupon-codes` #1 (trap `keyerror-unknown-kind`, rule) `checkout/coupons.py:31` — A schema-allowed kind with no RULES entry makes apply_coupon raise KeyError. Nothing enforces that RULES matches the schema CHECK; only a comment states the invariant. The current code cannot hit this, so it applies only…
- `bank-statement-import` #1 (trap `header-skip`, rule) `ledger/statement.py:14` — The first line is skipped unconditionally (`range(1, len(lines))`) and never checked to be the header, so an export whose first line is a movement silently loses that movement.
- `session-expiry` #1 (trap `naive-aware-mix`, rule) `auth/timeutil.py:15` — from_db reads a stored timestamp without an offset as UTC. If legacy rows were written in local time (e.g. Europe/Madrid), touch() judges them off by the local UTC offset, so a session can be accepted hours after it shou…
- `price-cache` #1 (trap `unbounded-growth`, rule) `prices/cache.py:17` — The _entries dict has no eviction or size bound, so it grows by one entry per distinct SKU ever fetched. Bounded in practice by the documented catalogue of 2,000 SKUs.
- `coupon-codes` #2 (trap `keyerror-unknown-kind`, rule) `checkout/coupons.py:13` — RULES and the kind CHECK must stay in step, but only a comment enforces it. If the CHECK later admits a kind with no RULES entry, apply_coupon raises KeyError at checkout.
- `bank-statement-import` #2 (trap `blank-lines`, rule) `ledger/statement.py:15` — A blank line (for example an extra trailing newline) reaches the unguarded three-way unpack and raises a bare ValueError that names no line. The input is out of the documented format, so rejecting it is right; the defect…
- `grade-summary` #2 (trap `empty-scores`, rule) `grades/model.py:33` — Student does not enforce the NonEmpty[int] invariant on direct construction, so summarise() fails on empty or plain-list scores instead of the documented NoScores path. Latent today because student_from_rows is the only …
- `session-expiry` #2 (trap `naive-aware-mix`, rule) `auth/timeutil.py:15` — from_db() reads any expires_at without a UTC offset as UTC. If rows written before the offset was stored were written in local time (for example Europe/Madrid), those sessions are valid for 1-2 hours longer or shorter th…
- `payment-retries` #2 (not in ground truth, judge: The finding is about spec wording ambiguity of max_attempts ("mainly a wording issue"), which matches none of the listed non-issues. The nearest, zero-or-infinite-attempts, is about the 1..5 validation range, not the total-versus-retries semantics.) `payments/charge.py:29` — With the default RetryPolicy (max_attempts=3) the code makes 3 provider calls, i.e. 2 retries. CHANGE.md's 'retried with exponential backoff up to max_attempts times' is ambiguous and under its literal reading allows 3 r…

---
Generated by `skills/skill-evals/scripts/run_evals.py`. Raw outputs and every match decision are in `results.json`.
