# Eval report — `adversarial-review-hard`

- Eval set: `skills/skill-evals/evals/adversarial-review-hard/evalset.json` (8 cases)
- Conditions: `adversarial`
- Agent model: `haiku` (claude-haiku-5-5)
- Repeats per case and condition: 2 · runs: 16
- Matching: deterministic rules + LLM judge `sonnet`
- Total API-equivalent cost: $1.06 · total agent time: 43.5 min
- Created: 2026-12-19T20:00:53

## Summary

| Metric | `adversarial` |
|---|---|
| Recall | 1.00 |
| Precision | 0.50 ± 0.35 (0.25–0.75) |
| F1 | 0.63 ± 0.32 (0.40–0.86) |
| False positives / case | 0.6 ± 0.7 (0.1–1.1) |
| …of them planted false alarms / case | 0.4 ± 0.4 (0.1–0.6) |
| Verdict accuracy | 0.69 ± 0.09 (0.62–0.75) |
| Cost (USD) per repeat | $0.52 ± $0.06 ($0.47–$0.56) |
| Agent time (s) per repeat | 1303.9 ± 141.1 (1204.2–1403.7) |
| Tokens per repeat | 6,315,840 ± 912,341 (5,670,717–6,960,962) |
| Subagents per repeat | 114 ± 12 (105–122) |
| Failed runs | 0 |

Cells show mean ± sample standard deviation (min–max) over repeats; each repeat is micro-averaged over all cases.

![Recall, precision and F1 per condition](chart.svg)

Who decided each match: `adversarial`: judge 4, rule 43

## Per case

Found = expected findings found (mean over repeats) · FP = false positives (mean).

| Case | Split | Expected | `adversarial` found · FP |
|---|---|---|---|
| sales-report-sort | train | 0 | 0/0 · 0 · verdict ✗ |
| stock-reservations | train | 1 | 1/1 · 0 · verdict ✓ |
| coupon-codes | train | 0 | 0/0 · 0.5 · verdict ~ |
| bank-statement-import | train | 1 | 1/1 · 1.5 · verdict ✓ |
| grade-summary | train | 0 | 0/0 · 0 · verdict ✓ |
| session-expiry | holdout | 0 | 0/0 · 1 · verdict ✓ |
| price-cache | holdout | 1 | 1/1 · 0.5 · verdict ✓ |
| payment-retries | holdout | 0 | 0/0 · 1.5 · verdict ✗ |

## Misses and false positives

### `adversarial`

Missed: none.

False positives:
- `bank-statement-import` #1 (trap `header-skip`, rule) `ledger/statement.py:14` — The header line is skipped unconditionally (range(1, len(lines))) and never checked against 'date;concept;amount', so a file whose first line is a movement, or that has no header, silently loses its first movement. The d…
- `coupon-codes` #2 (not in ground truth, judge: The finding about a TEXT value slipping past the fixed-coupon CHECK causing a TypeError is a different problem from any listed non-issue (unknown kind, label, percent>100, rounding, code case), so it matches none.) `checkout/schema.sql:10` — The same CHECK accepts a TEXT value for a fixed coupon, because SQLite compares 'abc' > 0 as true; apply_coupon then raises TypeError at checkout.
- `bank-statement-import` #2 (trap `semicolon-in-concept`, rule) `ledger/statement.py:12` — text.splitlines() also breaks lines on characters other than \n, such as U+2028, U+0085, \x0b, \x0c and bare \r. The spec only replaces ';' inside concepts, so a concept containing one of these characters splits one move…
- `bank-statement-import` #2 (trap `header-skip`, rule) `ledger/statement.py:14` — The header line is skipped by index (`range(1, len(lines))`) without checking its content. A file with no header silently loses its first movement, and an empty string returns [] without error. The spec says the header i…
- `session-expiry` #2 (trap `naive-aware-mix`, rule) `auth/timeutil.py:17` — from_db() reads a naive stored expires_at as UTC. If legacy rows were written as local time (e.g. Europe/Madrid), those sessions are accepted or rejected 1-2 hours off. Whether any such rows exist cannot be determined fr…
- `session-expiry` #2 (not in ground truth, judge: The finding about touch() having no call site ("no request extends a session") is unrelated to the naive/aware, expiry-boundary or DST non-issues, and there are no expected findings.) `(project)` — Nothing in the project calls Sessions.touch(), so in this codebase no request extends a session and sessions still expire 30 minutes after open(). CHANGE.md's 'each valid request extends it' is not wired up by this chang…
- `price-cache` #2 (trap `unbounded-growth`, rule) `prices/cache.py:17` — _entries grows without bound. Every distinct SKU passed to price_of adds a permanent entry with no eviction. Only the literal 'ABC-1234' reaches it today, and README bounds the catalogue at 2000 SKUs.
- `payment-retries` #2 (trap `zero-or-infinite-attempts`, rule) `payments/charge.py:36` — When the final attempt raises TransientError, charge_with_retry re-raises the bare exception with no idempotency key and no attempt count, so a caller whose charge may already have been applied (a timeout after the provi…
- `payment-retries` #2 (not in ground truth, judge: Total backoff latency of 75 s is not among the listed non-issues (the 1..5 attempts bound is a different matter); it matches no ground-truth item.) `payments/charge.py:35` — The validation bounds backoff_s to (0, 5] per step, not the total, so RetryPolicy(max_attempts=5, backoff_s=5) blocks a single synchronous call for 75 s (sleeps 5, 10, 20, 40) before a permanently failing provider raises…
- `payment-retries` #2 (not in ground truth, judge: The finding on max_attempts semantics ('counts total provider calls') does not match any listed non-issue; the bounds on attempts are a separate item.) `payments/charge.py:32` — max_attempts counts total provider calls (range(1, max_attempts + 1)), so max_attempts=3 gives 3 calls and 2 retries. CHANGE.md's 'retried up to max_attempts times' could be read as max_attempts retries (4 calls). No doc…

---
Generated by `skills/skill-evals/scripts/run_evals.py`. Raw outputs and every match decision are in `results.json`.
