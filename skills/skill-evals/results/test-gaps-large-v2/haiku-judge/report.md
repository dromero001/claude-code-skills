# Eval report — `skills/test-gaps`

- Eval set: `skills/skill-evals/evals/test-gaps/evalset-large-v2.json` (2 cases)
- Conditions: `baseline`, `with-skill`
- Agent model: `haiku` (claude-haiku-5-5)
- Repeats per case and condition: 5 · runs: 20
- Matching: deterministic rules + LLM judge `sonnet`
- Total API-equivalent cost: $0.31 · total agent time: 27.6 min
- Created: 2026-12-28T11:06:56

## Summary

| Metric | `baseline` | `with-skill` |
|---|---|---|
| Recall | 0.84 ± 0.09 (0.80–1.00) | 0.84 ± 0.09 (0.80–1.00) |
| Precision | 0.59 ± 0.06 (0.50–0.67) | 0.68 ± 0.09 (0.57–0.83) |
| F1 | 0.69 ± 0.06 (0.62–0.77) | 0.75 ± 0.09 (0.67–0.91) |
| False positives / case | 1.5 ± 0.4 (1.0–2.0) | 1.0 ± 0.4 (0.5–1.5) |
| …of them planted false alarms / case | 1.5 ± 0.4 (1.0–2.0) | 1.0 ± 0.4 (0.5–1.5) |
| Verdict accuracy | 0.50 | 0.50 |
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
| subscriptions-large-v2 | holdout | 5 | 4.2/5 · 1.4 · verdict ✓ | 4.2/5 · 1 · verdict ✓ |
| subscriptions-large-adequate-v2 | holdout | 0 | 0/0 · 1.6 · verdict ✗ | 0/0 · 1 · verdict ✗ |

## Misses and false positives

### `baseline`

Missed (share of runs that found it):
- `subscriptions-large-v2` / **yearly-invoice-and-renewal-untested** (20%) — no test invoices or renews a yearly subscription: `price(plan, "month")` in build_invoice and `next_renewal(..., "month")` in renew leave every test green. None of the classic mutations makes that mistake, so mutate_diff.py cannot show it

False positives:
- `subscriptions-large-v2` #1 (trap `month-ends-tested`, rule) `billing/periods.py:6` — The rule that renewal stays on the 28th after a February (counted from the last renewal day, so 28 Feb then 28 Mar) is not tested across consecutive renewals. Only single steps from 31 Jan and 29 Feb 2028 are checked, so…
- `subscriptions-large-adequate-v2` #1 (trap `month-ends-tested`, rule) `billing/periods.py:6` — CHANGE.md requires renewals to always count from the last renewal day, so after 28 February the subscription stays on the 28th. No test chains two renewals from a clipped date, so an implementation that re-anchors to the…
- `subscriptions-large-adequate-v2` #1 (trap `tax-tested`, rule) `billing/invoice.py:47` — CHANGE.md says sales to countries other than ES/FR/DE/PT are refused. The refusal is only tested on tax_for directly. No test calls build_invoice with an unknown country, and most invoice tests mock tax_for. A change tha…
- `subscriptions-large-adequate-v2` #1 (trap `gateway-timeout-tested`, rule) `tests/test_life.py:65` — CHANGE.md says that after a gateway timeout 'the next try charges the same invoice'. The test checks only that the invoice number matches. It does not check the amount charged, and the retry uses the same usage, no coupo…
- `subscriptions-large-v2` #2 (trap `month-ends-tested`, rule) `billing/periods.py:12` — The spec requires that renewal is always counted from the last renewal day, and that after 28 February it stays on the 28th. No test chains renewals through a clamped date: the only clamping cases are a single step from …
- `subscriptions-large-adequate-v2` #2 (trap `month-ends-tested`, rule) `billing/periods.py:12` — CHANGE.md requires that after 28 February the renewal stays on the 28th, counted from the last renewal day. Only the single step 31 Jan to 28 Feb and the leap-day step 29 Feb 2028 to 28 Feb 2029 are tested. No test check…
- `subscriptions-large-adequate-v2` #2 (trap `tax-tested`, rule) `billing/invoice.py:47` — CHANGE.md says customers from countries we do not sell to are refused. The refusal is tested only at the tax_for level (tests/test_tax.py). No test shows that build_invoice refuses such a customer, so a change at invoice…
- `subscriptions-large-v2` #3 (trap `month-ends-tested`, rule) `billing/periods.py:12` — CHANGE.md requires that renewals are always counted from the last renewal day, so after a short month the day stays on the 28th (31 Jan, then 28 Feb, then 28 Mar). Tests only check one step from each starting date, never…
- `subscriptions-large-v2` #3 (trap `equal-price-equivalent`, rule) `tests/test_plans.py:68` — test_whoever_subscribes_takes_the_first_one only asserts the default value of the test helper's Subscription fixture. It exercises no code in billing/seats.py and cannot fail unless the dataclass default changes.
- `subscriptions-large-adequate-v2` #3 (trap `month-ends-tested`, rule) `billing/periods.py:6` — CHANGE.md requires that a monthly subscription stays on the 28th after 28 February ("always counted from the last renewal day"). No test chains renewals across a short month. The only tests call next_renewal once from 31…
- `subscriptions-large-v2` #4 (trap `month-ends-tested`, rule) `billing/periods.py:6` — The spec says renewal is always counted from the last renewal day, so after 28 February the subscription stays on the 28th. The tests check only single-step month-end results, never a chain such as Jan 31 -> Feb 28 -> Ma…
- `subscriptions-large-v2` #4 (trap `equal-price-equivalent`, rule) `tests/test_plans.py:67` — test_whoever_subscribes_takes_the_first_one asserts the default of the test helper's subscription() factory, not any billing behaviour, so it tests the fixture rather than the change.
- `subscriptions-large-adequate-v2` #4 (trap `tax-tested`, rule) `billing/invoice.py:47` — CHANGE.md says customers in countries other than ES/FR/DE/PT are refused. The refusal is only tested inside tax_for. At the invoice level, every build_invoice test stubs tax_for except the one Spanish annual case, so no …
- `subscriptions-large-v2` #5 (trap `month-ends-tested`, rule) `billing/periods.py:8` — The spec says renewal is always counted from the last renewal day, so a day that was cut to 28 February comes back to the 28th afterwards (31 Jan to 28 Feb to 28 Mar). No test chains renewals through a short month. Compu…
- `subscriptions-large-adequate-v2` #5 (trap `month-ends-tested`, rule) `billing/periods.py:6` — CHANGE.md requires renewals to count from the last renewal day, so after 28 February a subscription stays on the 28th. No test chains renewals through a short month, and every renewal test uses a start day equal to the r…

### `with-skill`

Missed (share of runs that found it):
- `subscriptions-large-v2` / **yearly-invoice-and-renewal-untested** (20%) — no test invoices or renews a yearly subscription: `price(plan, "month")` in build_invoice and `next_renewal(..., "month")` in renew leave every test green. None of the classic mutations makes that mistake, so mutate_diff.py cannot show it

False positives:
- `subscriptions-large-v2` #1 (trap `month-ends-tested`, rule) `billing/periods.py:12` — The rule that after 28 February the renewal stays on the 28th is only checked for one step (Jan 31 to Feb 28). The chain Feb 28 to Mar 28, which the description names explicitly, is never asserted.
- `subscriptions-large-adequate-v2` #1 (trap `month-ends-tested`, rule) `billing/periods.py:6` — CHANGE.md promises that renewals are counted from the last renewal day, so after 28 February the subscription stays on the 28th (1/31 -> 2/28 -> 3/28). No test checks the step after a short month; the only tests are 1/31…
- `subscriptions-large-v2` #2 (trap `month-ends-tested`, rule) `billing/periods.py:12` — CHANGE.md says that after 28 February the renewal stays on the 28th, counted from the last renewal day. No test takes a renewal day of 28 February in a non-leap year (or the 28th after an adjusted month) to the next mont…
- `subscriptions-large-v2` #2 (trap `equal-price-equivalent`, rule) `tests/test_plans.py:67` — SeatsTest.test_whoever_subscribes_takes_the_first_one asserts the default value of the test fixture's dataclass (seats_used == 1), not any behaviour of the change, so it cannot fail because of the change.
- `subscriptions-large-adequate-v2` #2 (trap `month-ends-tested`, rule) `billing/periods.py:6` — The CHANGE.md rule "always counted from the last renewal day (after 28 February it stays on the 28th)" is not exercised for a renewal on the 28th. No test starts from day 28 of any month, so a wrong implementation that m…
- `subscriptions-large-v2` #3 (trap `month-ends-tested`, rule) `billing/periods.py:12` — CHANGE.md says renewals always count from the last renewal day, so after 28 February the subscription stays on the 28th. The tests check single steps only (Jan 31 -> Feb 28, Feb 29 2028 -> Feb 28 2029). No test renews fr…
- `subscriptions-large-adequate-v2` #3 (trap `month-ends-tested`, rule) `billing/periods.py:6` — CHANGE.md says a renewal 'always counted from the last renewal day (after 28 February it stays on the 28th)'. The only test checks the first step (31 Jan -> 28 Feb). No test checks the next step from the clamped date (28…
- `subscriptions-large-adequate-v2` #4 (trap `month-ends-tested`, rule) `billing/periods.py:12` — CHANGE.md requires that a monthly renewal chain keeps the 28th after 28 February ("always counted from the last renewal day (after 28 February it stays on the 28th)"). No test renews from a 28th that came from a shorter …
- `subscriptions-large-v2` #5 (trap `month-ends-tested`, rule) `billing/periods.py:12` — The month-end rule that persists across renewals is not tested. The description says that after 28 February the renewal stays on the 28th, because it is counted from the last renewal day. The tests only check single step…
- `subscriptions-large-adequate-v2` #5 (trap `month-ends-tested`, rule) `billing/periods.py:270` — CHANGE.md requires that a month-end renewal keeps counting from the last renewal day (after 28 February it stays on the 28th). The tests only check one step from a clamped date (31 Jan to 28 Feb). No test renews twice, s…

---
Generated by `skills/skill-evals/scripts/run_evals.py`. Raw outputs and every match decision are in `results.json`.
