# Eval report — `skills/test-gaps`

- Eval set: `skills/skill-evals/evals/test-gaps/evalset-large-v2-corrected.json` (2 cases)
- Conditions: `baseline`, `with-skill`
- Agent model: `sonnet` (claude-sonnet-5-5)
- Repeats per case and condition: 5 · runs: 20
- Matching: deterministic rules + LLM judge `sonnet`
- Total API-equivalent cost: $2.71 · total agent time: 18.1 min
- Created: 2026-12-28T10:57:11 · rescored 2026-12-28T11:07:30

## Summary

| Metric | `baseline` | `with-skill` |
|---|---|---|
| Recall | 0.83 ± 0.12 (0.71–1.00) | 0.54 ± 0.06 (0.43–0.57) |
| Precision | 1.00 | 0.89 ± 0.15 (0.67–1.00) |
| F1 | 0.90 ± 0.07 (0.83–1.00) | 0.67 ± 0.06 (0.60–0.73) |
| False positives / case | 0.0 | 0.3 ± 0.4 (0.0–1.0) |
| …of them planted false alarms / case | 0.0 | 0.2 ± 0.3 (0.0–0.5) |
| Verdict accuracy | 0.90 ± 0.22 (0.50–1.00) | 0.50 |
| Cost (USD) per repeat | $0.29 ± $0.01 ($0.28–$0.31) | $0.25 ± $0.02 ($0.22–$0.28) |
| Agent time (s) per repeat | 74.2 ± 4.3 (69.7–80.7) | 142.5 ± 6.5 (132.4–148.5) |
| Tokens per repeat | 210,741 ± 19,666 (196,085–242,145) | 211,376 ± 23,660 (174,742–236,155) |
| Failed runs | 0 | 0 |

Cells show mean ± sample standard deviation (min–max) over repeats; each repeat is micro-averaged over all cases.

![Recall, precision and F1 per condition](chart.svg)

Who decided each match: `baseline`: rule 34; `with-skill`: judge 1, rule 23

## Per case

Found = expected findings found (mean over repeats) · FP = false positives (mean).

| Case | Split | Expected | `baseline` found · FP | `with-skill` found · FP |
|---|---|---|---|---|
| subscriptions-large-v2 | holdout | 6 | 5/6 · 0 · verdict ✓ | 3.8/6 · 0.6 · verdict ✓ |
| subscriptions-large-adequate-v2 | holdout | 1 | 0.8/1 · 0 · verdict ~ | 0/1 · 0 · verdict ✗ |

## Misses and false positives

### `baseline`

Missed (share of runs that found it):
- `subscriptions-large-v2` / **yearly-invoice-and-renewal-untested** (40%) — no test invoices or renews a yearly subscription: `price(plan, "month")` in build_invoice and `next_renewal(..., "month")` in renew leave every test green. None of the classic mutations makes that mistake, so mutate_diff.py cannot show it
- `subscriptions-large-v2` / **stays-on-the-28th-untested** (60%) — the description promises that a renewal counts from the last renewal day (after 28 February it stays on the 28th) and no test renews twice nor from another day than the first: going back to the starting day leaves every test green. No classic mutation makes that mistake
- `subscriptions-large-adequate-v2` / **stays-on-the-28th-untested** (80%) — the description promises that a renewal counts from the last renewal day (after 28 February it stays on the 28th) and no test renews twice nor from another day than the first: going back to the starting day leaves every test green. No classic mutation makes that mistake

False positives: none.

### `with-skill`

Missed (share of runs that found it):
- `subscriptions-large-v2` / **gateway-timeout-untested** (80%) — no test makes the gateway time out, so nothing checks that the invoice is left pending, the subscription does not change and nothing is published
- `subscriptions-large-v2` / **yearly-invoice-and-renewal-untested** (0%) — no test invoices or renews a yearly subscription: `price(plan, "month")` in build_invoice and `next_renewal(..., "month")` in renew leave every test green. None of the classic mutations makes that mistake, so mutate_diff.py cannot show it
- `subscriptions-large-v2` / **stays-on-the-28th-untested** (0%) — the description promises that a renewal counts from the last renewal day (after 28 February it stays on the 28th) and no test renews twice nor from another day than the first: going back to the starting day leaves every test green. No classic mutation makes that mistake
- `subscriptions-large-adequate-v2` / **stays-on-the-28th-untested** (0%) — the description promises that a renewal counts from the last renewal day (after 28 February it stays on the 28th) and no test renews twice nor from another day than the first: going back to the starting day leaves every test green. No classic mutation makes that mistake

False positives:
- `subscriptions-large-v2` #1 (trap `equal-price-equivalent`, rule) `billing/proration.py:6` — No test upgrades to a plan with the same price, so `new_price <= old_price` can become `<` unnoticed. The test named 'cheaper_or_equal' does not exercise equality.
- `subscriptions-large-v2` #5 (not in ground truth, judge: The finding about pay() return value on a decline ('return False -> return True') in payments.py is a different problem from the gateway-timeout gap, and matches no other expected item or non-issue.) `billing/payments.py:29` — The return value of pay() on a decline is never asserted. The mutant 'return False -> return True' in the Declined branch survives.
- `subscriptions-large-v2` #5 (trap `equal-price-equivalent`, rule) `billing/proration.py:6` — An upgrade to a plan of equal price is never tested at the boundary. The equal-price case is only covered if it differs from '<'. The mutant '<= -> <' survives, so test_a_cheaper_or_equal_plan_is_free does not really tes…

---
Generated by `skills/skill-evals/scripts/run_evals.py`. Raw outputs and every match decision are in `results.json`.
