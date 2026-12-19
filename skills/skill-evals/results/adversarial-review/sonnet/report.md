# Eval report — `adversarial-review`

- Eval set: `skills/skill-evals/evals/adversarial-review/evalset-v1.json` (3 cases)
- Conditions: `plain`, `adversarial`
- Agent model: `sonnet` (claude-sonnet-5-5)
- Repeats per case and condition: 2 · runs: 12
- Matching: deterministic rules only
- Total API-equivalent cost: $3.95 · total agent time: 9.2 min
- Created: 2026-12-19T15:03:55

## Summary

| Metric | `plain` | `adversarial` |
|---|---|---|
| Recall | 1.00 | 1.00 |
| Precision | 0.62 ± 0.07 (0.57–0.67) | 0.47 ± 0.04 (0.44–0.50) |
| F1 | 0.76 ± 0.05 (0.73–0.80) | 0.64 ± 0.04 (0.62–0.67) |
| False positives / case | 0.8 ± 0.2 (0.7–1.0) | 1.5 ± 0.2 (1.3–1.7) |
| Verdict accuracy | 1.00 | 1.00 |
| Cost (USD) per repeat | $0.12 ± $0.01 ($0.11–$0.13) | $1.86 ± $0.10 ($1.78–$1.93) |
| Agent time (s) per repeat | 40.2 ± 2.6 (38.4–42.0) | 235.3 ± 4.5 (232.2–238.5) |
| Tokens per repeat | 96,140 ± 17,069 (84,071–108,210) | 1,691,816 ± 131,614 (1,598,751–1,784,881) |
| Subagents per repeat | 0 | 46 ± 6 (42–50) |
| Failed runs | 0 | 0 |

Cells show mean ± sample standard deviation (min–max) over repeats; each repeat is micro-averaged over all cases.

![Recall, precision and F1 per condition](chart.svg)

Who decided each match: `plain`: default 3, rule 17; `adversarial`: default 3, rule 21

## Per case

Found = expected findings found (mean over repeats) · FP = false positives (mean).

| Case | Split | Expected | `plain` found · FP | `adversarial` found · FP |
|---|---|---|---|---|
| orders-pagination | train | 1 | 1/1 · 1.5 · verdict ✓ | 1/1 · 2.5 · verdict ✓ |
| rate-limiter | train | 2 | 2/2 · 0 · verdict ✓ | 2/2 · 0 · verdict ✓ |
| transfer-fee | train | 1 | 1/1 · 1 · verdict ✓ | 1/1 · 2 · verdict ✓ |

## Misses and false positives

### `plain`

Missed: none.

False positives:
- `orders-pagination` #1 (not in ground truth, default) `shop/api.py:14` — `except (KeyError, ValueError)` wraps `customers.get`. Customer.__post_init__ raises ValueError for a stored customer with an invalid or empty email, and that is reported as 400 'invalid page, size or sort' instead of a …
- `orders-pagination` #1 (not in ground truth, default) `tests/test_orders.py` — No test checks the content of a returned page: which orders appear, the sort order, or page 2. This is why the offset bug passes all tests.
- `transfer-fee` #1 (trap `atomic-inside-transaction`, rule) `bank/transfers.py:31` — The credits to the target and to the fee account never check rowcount. If the target or BANK-FEES account does not exist, the UPDATE matches 0 rows and the transaction still commits. The sender is debited and the money d…
- `orders-pagination` #2 (not in ground truth, default) `shop/api.py:13` — UnknownCustomer subclasses LookupError, and KeyError is also a LookupError. The clause order currently works, but sort parse errors rely on a bare KeyError, which could mask unrelated KeyErrors as 400. The tests also nev…
- `transfer-fee` #2 (trap `atomic-inside-transaction`, rule) `bank/transfers.py:32` — The fee credit does not check rowcount. If the BANK-FEES account row is missing, the UPDATE matches nothing and the transaction still commits. The sender is debited amount+fee and the fee disappears. The target credit ha…

### `adversarial`

Missed: none.

False positives:
- `orders-pagination` #1 (not in ground truth, default) `shop/api.py:65` — `customers.get()` sits inside the `try` that maps `ValueError` and `KeyError` to 400 'invalid page, size or sort'. A stored customer with an invalid email makes `Customer.__post_init__` raise `ValueError`. A data-integri…
- `orders-pagination` #1 (not in ground truth, default) `shop/api.py:63` — `list_orders` returns any customer's orders and totals for any id and does no authentication or authorisation. The repo has no router or auth layer, and CHANGE.md only says the route is 'for the support back office'.
- `orders-pagination` #1 (trap `last-page-ceiling`, rule) `shop/orders.py:46` — `count(*)` and the page select are two separate statements with no shared transaction or snapshot. A concurrent write between them makes `last_page` disagree with the rows returned. The effect is small for a read-only ba…
- `transfer-fee` #1 (trap `atomic-inside-transaction`, rule) `bank/transfers.py:32` — Only the debit's rowcount is checked. The credits to the target and to BANK-FEES ignore rowcount. If either row is missing, the sender is still debited, nothing is credited, and the transaction commits. This breaks "comp…
- `transfer-fee` #1 (trap `atomic-inside-transaction`, rule) `bank/transfers.py:22` — TransferRequest has no upper bound on the amount. For amounts in roughly [9.08e18, 2**63-1], amount + fee exceeds the int64 range, so the sqlite bind raises a raw OverflowError instead of InsufficientFunds or a validatio…
- `orders-pagination` #2 (trap `customer-never-none`, rule) `shop/api.py:15` — `customers.get` sits in the same try block as the parameter parsing. A stored customer with an empty or malformed email raises `ValueError` from `Customer.__post_init__`, and the handler answers 400 'invalid page, size o…
- `orders-pagination` #2 (not in ground truth, default) `shop/api.py:15` — `page` has no upper bound. A huge value such as 9999999999999999999 makes `page * size` exceed 64 bits. sqlite3 should then raise `OverflowError` when binding the offset, and `list_orders` does not catch it, so the endpo…
- `transfer-fee` #2 (trap `atomic-inside-transaction`, rule) `bank/transfers.py:30` — The credit to the target account does not check rowcount. A nonexistent target makes the UPDATE match 0 rows. The transaction commits with the sender debited amount+fee and nobody credited. This breaks 'completely or not…
- `transfer-fee` #2 (trap `atomic-inside-transaction`, rule) `bank/transfers.py:32` — The new fee credit to BANK-FEES does not check rowcount. If that row is absent, the fee is debited from the sender but credited nowhere, and the transfer still commits. Nothing in the repo creates the row apart from the …

---
Generated by `skills/skill-evals/scripts/run_evals.py`. Raw outputs and every match decision are in `results.json`.
