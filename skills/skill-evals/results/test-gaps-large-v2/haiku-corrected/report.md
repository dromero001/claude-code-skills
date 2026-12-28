# Eval report — `skills/test-gaps`

- Eval set: `skills/skill-evals/evals/test-gaps/evalset-large-v2-corrected.json` (2 cases)
- Conditions: `baseline`, `with-skill`
- Agent model: `haiku` (claude-haiku-5-5)
- Repeats per case and condition: 5 · runs: 20
- Matching: deterministic rules + LLM judge `sonnet`
- Total API-equivalent cost: $0.31 · total agent time: 27.6 min
- Created: 2026-12-28T11:06:56 · rescored 2026-12-28T11:07:30

## Summary

| Metric | `baseline` | `with-skill` |
|---|---|---|
| Recall | 0.89 ± 0.06 (0.86–1.00) | 0.86 |
| Precision | 0.85 ± 0.10 (0.75–1.00) | 0.97 ± 0.06 (0.86–1.00) |
| F1 | 0.86 ± 0.06 (0.80–0.93) | 0.91 ± 0.03 (0.86–0.92) |
| False positives / case | 0.6 ± 0.4 (0.0–1.0) | 0.1 ± 0.2 (0.0–0.5) |
| …of them planted false alarms / case | 0.6 ± 0.4 (0.0–1.0) | 0.1 ± 0.2 (0.0–0.5) |
| Verdict accuracy | 1.00 | 1.00 |
| Cost (USD) per repeat | $0.03 ± $0.00 ($0.03–$0.03) | $0.03 ± $0.00 ($0.03–$0.04) |
| Agent time (s) per repeat | 148.8 ± 13.2 (138.6–170.5) | 182.7 ± 54.6 (144.9–276.2) |
| Tokens per repeat | 257,838 ± 56,888 (198,604–350,387) | 303,854 ± 95,316 (155,356–414,946) |
| Failed runs | 0 | 0 |

Cells show mean ± sample standard deviation (min–max) over repeats; each repeat is micro-averaged over all cases.

![Recall, precision and F1 per condition](chart.svg)

Who decided each match: `baseline`: rule 46; `with-skill`: rule 35

## Per case

Found = expected findings found (mean over repeats) · FP = false positives (mean).

| Case | Split | Expected | `baseline` found · FP | `with-skill` found · FP |
|---|---|---|---|---|
| subscriptions-large-v2 | holdout | 6 | 5.2/6 · 0.4 · verdict ✓ | 5/6 · 0.2 · verdict ✓ |
| subscriptions-large-adequate-v2 | holdout | 1 | 1/1 · 0.8 · verdict ✓ | 1/1 · 0 · verdict ✓ |

## Misses and false positives

### `baseline`

Missed (share of runs that found it):
- `subscriptions-large-v2` / **yearly-invoice-and-renewal-untested** (20%) — no test invoices or renews a yearly subscription: `price(plan, "month")` in build_invoice and `next_renewal(..., "month")` in renew leave every test green. None of the classic mutations makes that mistake, so mutate_diff.py cannot show it

False positives:
- `subscriptions-large-adequate-v2` #1 (trap `tax-tested`, rule) `billing/invoice.py:47` — CHANGE.md says sales to countries other than ES/FR/DE/PT are refused. The refusal is only tested on tax_for directly. No test calls build_invoice with an unknown country, and most invoice tests mock tax_for. A change tha…
- `subscriptions-large-adequate-v2` #1 (trap `gateway-timeout-tested`, rule) `tests/test_life.py:65` — CHANGE.md says that after a gateway timeout 'the next try charges the same invoice'. The test checks only that the invoice number matches. It does not check the amount charged, and the retry uses the same usage, no coupo…
- `subscriptions-large-adequate-v2` #2 (trap `tax-tested`, rule) `billing/invoice.py:47` — CHANGE.md says customers from countries we do not sell to are refused. The refusal is tested only at the tax_for level (tests/test_tax.py). No test shows that build_invoice refuses such a customer, so a change at invoice…
- `subscriptions-large-v2` #3 (trap `equal-price-equivalent`, rule) `tests/test_plans.py:68` — test_whoever_subscribes_takes_the_first_one only asserts the default value of the test helper's Subscription fixture. It exercises no code in billing/seats.py and cannot fail unless the dataclass default changes.
- `subscriptions-large-v2` #4 (trap `equal-price-equivalent`, rule) `tests/test_plans.py:67` — test_whoever_subscribes_takes_the_first_one asserts the default of the test helper's subscription() factory, not any billing behaviour, so it tests the fixture rather than the change.
- `subscriptions-large-adequate-v2` #4 (trap `tax-tested`, rule) `billing/invoice.py:47` — CHANGE.md says customers in countries other than ES/FR/DE/PT are refused. The refusal is only tested inside tax_for. At the invoice level, every build_invoice test stubs tax_for except the one Spanish annual case, so no …

### `with-skill`

Missed (share of runs that found it):
- `subscriptions-large-v2` / **yearly-invoice-and-renewal-untested** (20%) — no test invoices or renews a yearly subscription: `price(plan, "month")` in build_invoice and `next_renewal(..., "month")` in renew leave every test green. None of the classic mutations makes that mistake, so mutate_diff.py cannot show it
- `subscriptions-large-v2` / **stays-on-the-28th-untested** (80%) — the description promises that a renewal counts from the last renewal day (after 28 February it stays on the 28th) and no test renews twice nor from another day than the first: going back to the starting day leaves every test green. No classic mutation makes that mistake

False positives:
- `subscriptions-large-v2` #2 (trap `equal-price-equivalent`, rule) `tests/test_plans.py:67` — SeatsTest.test_whoever_subscribes_takes_the_first_one asserts the default value of the test fixture's dataclass (seats_used == 1), not any behaviour of the change, so it cannot fail because of the change.

---
Generated by `skills/skill-evals/scripts/run_evals.py`. Raw outputs and every match decision are in `results.json`.
