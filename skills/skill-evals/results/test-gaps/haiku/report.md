# Eval report — `skills/test-gaps`

- Eval set: `skills/skill-evals/evals/test-gaps/evalset.json` (10 cases)
- Conditions: `baseline`, `with-skill`
- Agent model: `haiku` (claude-haiku-5-5)
- Repeats per case and condition: 2 · runs: 40
- Matching: deterministic rules only
- Total API-equivalent cost: $0.15 · total agent time: 13.8 min
- Created: 2026-12-20T08:53:05

## Summary

| Metric | `baseline` | `with-skill` |
|---|---|---|
| Recall | 0.91 | 0.95 ± 0.06 (0.91–1.00) |
| Precision | 0.72 ± 0.07 (0.67–0.77) | 0.96 ± 0.06 (0.92–1.00) |
| F1 | 0.80 ± 0.05 (0.77–0.83) | 0.95 ± 0.00 (0.95–0.96) |
| False positives / case | 0.4 ± 0.1 (0.3–0.5) | 0.1 ± 0.1 (0.0–0.1) |
| …of them planted false alarms / case | 0.3 ± 0.1 (0.3–0.4) | 0.1 ± 0.1 (0.0–0.1) |
| Verdict accuracy | 0.85 ± 0.07 (0.80–0.90) | 0.95 ± 0.07 (0.90–1.00) |
| Cost (USD) per repeat | $0.03 ± $0.00 ($0.03–$0.03) | $0.04 ± $0.00 ($0.04–$0.04) |
| Agent time (s) per repeat | 207.5 ± 19.6 (193.6–221.3) | 206.8 ± 11.8 (198.4–215.2) |
| Tokens per repeat | 433,155 ± 6,511 (428,551–437,759) | 516,640 ± 29,617 (495,697–537,582) |
| Failed runs | 0 | 0 |

Cells show mean ± sample standard deviation (min–max) over repeats; each repeat is micro-averaged over all cases.

![Recall, precision and F1 per condition](chart.svg)

Who decided each match: `baseline`: default 1, rule 49; `with-skill`: rule 38

## Per case

Found = expected findings found (mean over repeats) · FP = false positives (mean).

| Case | Split | Expected | `baseline` found · FP | `with-skill` found · FP |
|---|---|---|---|---|
| shipping-free-threshold | train | 1 | 1/1 · 0 · verdict ✓ | 1/1 · 0 · verdict ✓ |
| withdraw-insufficient-funds | train | 1 | 1/1 · 0.5 · verdict ✓ | 1/1 · 0 · verdict ✓ |
| coupon-weak-assertions | train | 2 | 1/2 · 0 · verdict ✓ | 2/2 · 0 · verdict ✓ |
| vat-only-mocked | holdout | 1 | 1/1 · 0 · verdict ✓ | 1/1 · 0 · verdict ✓ |
| rating-no-reviews | train | 1 | 1/1 · 1 · verdict ✓ | 1/1 · 0 · verdict ✓ |
| token-expiry-sleep | holdout | 2 | 2/2 · 0 · verdict ✓ | 2/2 · 0 · verdict ✓ |
| cancel-order-audit | train | 1 | 1/1 · 0.5 · verdict ✓ | 1/1 · 0 · verdict ✓ |
| refund-window | holdout | 2 | 2/2 · 0 · verdict ✓ | 1.5/2 · 0 · verdict ✓ |
| pagination-adequate | train | 0 | 0/0 · 1 · verdict ~ | 0/0 · 0 · verdict ✓ |
| usage-cap-adequate | holdout | 0 | 0/0 · 1 · verdict ✗ | 0/0 · 0.5 · verdict ~ |

## Misses and false positives

### `baseline`

Missed (share of runs that found it):
- `coupon-weak-assertions` / **cap-untested** (0%) — the 20 euro maximum discount is never exercised (no cart above 200)

False positives:
- `rating-no-reviews` #1 (trap `rounding-tested`, rule) `catalog/ratings.py:4` — The rounding test cannot tell rounding from truncation. The only case, [4, 4, 5] = 4.333, gives 4.3 under both round() and floor, so replacing round with truncation would still pass.
- `cancel-order-audit` #1 (trap `refund-tested`, rule) `tests/test_cancel.py:11` — The cancellation test checks only the status field. It does not check that a paid order is refunded only once with the right amount in the same call, nor that the returned object is the same order, so a regression in the…
- `usage-cap-adequate` #1 (trap `equivalent-cap-mutant`, rule) `billing/usage.py:8` — The description requires the charge to be rounded to the cent, but the only rounding test (usage 12.345 MB, expected 0.25) also passes if the charge is rounded up (ceiling to the cent) instead of to the nearest cent. Rep…
- `withdraw-insufficient-funds` #2 (not in ground truth, default) `bank/account.py:16` — The positive-amount rule is only tested at the value 0. A mutation such as `if amount == 0:` lets negative amounts through (a negative withdrawal would increase the balance), and the suite still passes.
- `rating-no-reviews` #2 (trap `rounding-tested`, rule) `tests/test_ratings.py:1` — The rounding test uses only one input (4.33 to 4.3). Since the implementation delegates to Python's round(), which rounds half to even, a change to the rounding rule (for example to half-up or truncation) that differs on…
- `pagination-adequate` #2 (trap `invalid-args-tested`, rule) `search/paging.py:2` — CHANGE.md requires `size` to be at least 1 in page_of, and the guard `size < 1` is only exercised with size 0. A mutant `size == 0` (or `size != ... ` style narrowing) passes every test, yet page_of(items, 1, -1) then re…
- `pagination-adequate` #2 (trap `invalid-args-tested`, rule) `search/paging.py:9` — The page_count size guard `size < 1` is only tested with size 0 (tests/test_paging.py:41). A mutant `size == 0` survives: page_count(5, -1) returns -5 instead of raising ValueError. The spec's 'size must be at least 1' r…
- `usage-cap-adequate` #2 (trap `equivalent-cap-mutant`, rule) `billing/usage.py:8` — The only rounding test uses 12.345 MB, which charges 0.2469 EUR and rounds to 0.25 under round-to-nearest. Rounding up to the next cent (ceil) also gives 0.25, so replacing round(...) with an up-rounding such as math.cei…

### `with-skill`

Missed (share of runs that found it):
- `refund-window` / **single-condition-cases-untested** (50%) — no test isolates each condition (paid but late, unpaid but recent): `and` -> `or` survives

False positives:
- `usage-cap-adequate` #2 (trap `equivalent-cap-mutant`, rule) `billing/usage.py:8` — CHANGE.md requires the charge to be rounded to the cent, but the only rounding test (12.345 MB -> 0.25) rounds up. Replacing round() with math.ceil (or any round-up rule) leaves every test green, so the rounding-down cas…

---
Generated by `skills/skill-evals/scripts/run_evals.py`. Raw outputs and every match decision are in `results.json`.
