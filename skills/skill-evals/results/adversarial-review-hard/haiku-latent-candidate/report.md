# Eval report — `adversarial-review-hard`

- Eval set: `skills/skill-evals/evals/adversarial-review-hard/evalset.json` (8 cases)
- Conditions: `adversarial`
- Agent model: `haiku` (claude-haiku-5-5)
- Repeats per case and condition: 2 · runs: 16
- Matching: deterministic rules + LLM judge `sonnet`
- Total API-equivalent cost: $1.11 · total agent time: 51.2 min
- Created: 2026-12-22T01:00:23

## Summary

| Metric | `adversarial` |
|---|---|
| Recall | 1.00 |
| Precision | 0.27 ± 0.05 (0.23–0.30) |
| F1 | 0.42 ± 0.06 (0.38–0.46) |
| False positives / case | 1.1 ± 0.3 (0.9–1.2) |
| …of them planted false alarms / case | 0.6 |
| Verdict accuracy | 0.56 ± 0.09 (0.50–0.62) |
| Cost (USD) per repeat | $0.53 ± $0.03 ($0.51–$0.55) |
| Agent time (s) per repeat | 1535.5 ± 4.5 (1532.3–1538.7) |
| Tokens per repeat | 6,746,488 ± 278,215 (6,549,760–6,943,215) |
| Subagents per repeat | 122 ± 8 (117–128) |
| Failed runs | 0 |

Cells show mean ± sample standard deviation (min–max) over repeats; each repeat is micro-averaged over all cases.

![Recall, precision and F1 per condition](chart.svg)

Who decided each match: `adversarial`: judge 8, rule 77

## Per case

Found = expected findings found (mean over repeats) · FP = false positives (mean).

| Case | Split | Expected | `adversarial` found · FP |
|---|---|---|---|
| sales-report-sort | train | 0 | 0/0 · 1.5 · verdict ✗ |
| stock-reservations | train | 1 | 1/1 · 1.5 · verdict ✓ |
| coupon-codes | train | 0 | 0/0 · 0 · verdict ✓ |
| bank-statement-import | train | 1 | 1/1 · 1.5 · verdict ✓ |
| grade-summary | train | 0 | 0/0 · 2 · verdict ✗ |
| session-expiry | holdout | 0 | 0/0 · 1 · verdict ~ |
| price-cache | holdout | 1 | 1/1 · 0 · verdict ✓ |
| payment-retries | holdout | 0 | 0/0 · 1 · verdict ✗ |

## Misses and false positives

### `adversarial`

Missed: none.

False positives:
- `sales-report-sort` #1 (trap `sql-injection-order-by`, judge: Flags interpolation of listing.column into ORDER BY as a risk, though it admits it is only set from the SORT_COLUMNS allowlist by parse_listing, which the non-issue describes as acceptable.) `reports/repo.py:16` — sales_page interpolates listing.column into SQL unchecked. Safe today because the only Listing is built by parse_listing from an allowlist, but a Listing built directly with a non-allowlisted column would run that text a…
- `sales-report-sort` #1 (not in ground truth, judge: Speculates about date text ordering in mixed formats; unrelated to either non-issue.) `reports/repo.py:16` — sort=date orders by created_at as text. If the real table stores dates in mixed formats or timezones, date order would be wrong. The only writer in the project is the test DDL with ISO dates, so the production data canno…
- `bank-statement-import` #1 (trap `header-skip`, rule) `ledger/statement.py:14` — The first line is skipped without checking that it is the header, so an input whose first line is a movement silently returns [] and loses that movement. Fix: check lines[0] == 'date;concept;amount' and raise otherwise.
- `bank-statement-import` #1 (trap `header-skip`, rule) `ledger/statement.py:14` — parse_statement('') and parse_statement('\n') return [] with no error, so a failed or empty export looks like a period with no movements. Fix: raise ValueError when the header is missing.
- `grade-summary` #1 (trap `score-range`, rule) `grades/summary.py:22` — `first=scores.first` returns the first element in the order the caller supplied. Rows passed out of term order give a `first` that is not the first score of the term. The documented contract (model.py:35) puts that order…
- `session-expiry` #1 (trap `naive-aware-mix`, rule) `auth/timeutil.py:16` — from_db reads naive expires_at text as UTC. If a pre-offset writer stored local time, legacy sessions would be shifted by the UTC offset, and test_legacy_naive_rows_are_utc encodes the convention, so it cannot detect thi…
- `payment-retries` #1 (not in ground truth, judge: The finding questions attempt counting ("max_attempts+1 calls" ambiguity), which matches none of the listed non-issues (idempotency key, 1..5 validation, frozen default, declines, unreachable raise) and no expected findings exist.) `payments/charge.py:32` — The code makes at most max_attempts provider calls in total, while CHANGE.md says charges are 'retried ... up to max_attempts times', which a literal reading turns into max_attempts retries, i.e. max_attempts+1 calls. Th…
- `sales-report-sort` #2 (trap `sql-injection-order-by`, rule) `reports/repo.py:16` — sales_page interpolates listing.column into SQL text without checking it. Listing has no __post_init__ validation, so a future caller that builds a Listing directly with an arbitrary column would make the query injectabl…
- `stock-reservations` #2 (not in ground truth, judge: Future-proofing concern about generic CHECK mapping; it concedes 'the mapping is correct for all current paths' and doesn't match the swapped-params bug.) `inventory/stock.py:30` — _update maps any IntegrityError whose message contains 'CHECK constraint failed' to OutOfStock. A future second CHECK on products would be reported as out of stock.
- `stock-reservations` #2 (not in ground truth, judge: Atomicity across multiple reserve calls is a different concern, not the swapped release parameters.) `inventory/stock.py:27` — Each reserve commits its own UPDATE, so a checkout that reserves cart lines one by one and fails on a later line leaves the earlier lines reserved. The spec does not say whether checkout must be all-or-nothing.
- `stock-reservations` #2 (not in ground truth, judge: Lock contention/OperationalError handling is unrelated to the release parameter swap.) `inventory/stock.py:27` — Under lock contention, reserve and release propagate sqlite3.OperationalError ('database is locked') with no retry and no mapping.
- `bank-statement-import` #2 (trap `semicolon-in-concept`, rule) `ledger/statement.py:12` — text.splitlines() splits on characters beyond '\n' (e.g. U+2028, U+0B, U+1C), although the format only defines '\n' as the line separator. A concept containing U+2028 is split into fragments and the parse raises ValueErr…
- `grade-summary` #2 (not in ground truth, judge: The finding about summarise not being wired into the dashboard ('no dashboard code uses it') matches neither non-issue (empty scores or score range) and there are no expected findings.) `CHANGE.md:3` — The change adds summarise but no dashboard code uses it, so the stated outcome (the dashboard shows the three values) is not delivered by this change. CHANGE.md lists only the two new files, so this may be intentional, b…
- `grade-summary` #2 (trap `empty-scores`, rule) `grades/model.py:33` — Student does not enforce its non-empty invariant, so summarise(Student('X', [])) raises ZeroDivisionError at summary.py:20 and summarise on a list-backed Student fails at scores.first.
- `grade-summary` #2 (trap `empty-scores`, rule) `grades/model.py:41` — A student with no scores makes student_from_rows raise NoScores. Nothing in this change catches it, so a dashboard that does not skip such students would fail. The skip is documented only in the docstring.
- `session-expiry` #2 (trap `naive-aware-mix`, rule) `auth/timeutil.py:16` — from_db reads offset-less expires_at text as UTC. If legacy rows were written in local time, sessions would stay valid 1-2 hours too long (or expire early in negative-offset zones).
- `payment-retries` #2 (not in ground truth, judge: The finding about missing amount_cents validation ("zero or negative amounts are passed to the provider unchecked") matches no non-issue, which cover idempotency key, attempt bounds, frozen default, declines, and the unreachable raise, and there are no expected findings.) `payments/charge.py:23` — charge_with_retry does not validate amount_cents, so zero or negative amounts are passed to the provider unchecked.

---
Generated by `skills/skill-evals/scripts/run_evals.py`. Raw outputs and every match decision are in `results.json`.
