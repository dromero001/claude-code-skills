# Eval report — `skills/test-gaps`

- Eval set: `skills/skill-evals/evals/test-gaps/evalset-large-corrected.json` (2 cases)
- Conditions: `baseline`, `with-skill`
- Agent model: `haiku` (claude-haiku-5-5)
- Repeats per case and condition: 5 · runs: 20
- Matching: deterministic rules + LLM judge `sonnet`
- Total API-equivalent cost: $0.33 · total agent time: 23.7 min
- Created: 2026-12-28T10:46:02 · rescored 2026-12-28T10:50:28

## Summary

| Metric | `baseline` | `with-skill` |
|---|---|---|
| Recall | 0.75 ± 0.09 (0.62–0.88) | 0.62 ± 0.09 (0.50–0.75) |
| Precision | 0.81 ± 0.07 (0.71–0.88) | 0.79 ± 0.13 (0.67–1.00) |
| F1 | 0.78 ± 0.08 (0.67–0.88) | 0.70 ± 0.10 (0.57–0.86) |
| False positives / case | 0.7 ± 0.3 (0.5–1.0) | 0.7 ± 0.4 (0.0–1.0) |
| …of them planted false alarms / case | 0.5 ± 0.5 (0.0–1.0) | 0.6 ± 0.4 (0.0–1.0) |
| Verdict accuracy | 1.00 | 1.00 |
| Cost (USD) per repeat | $0.03 ± $0.00 ($0.02–$0.03) | $0.03 ± $0.01 ($0.02–$0.04) |
| Agent time (s) per repeat | 116.3 ± 11.5 (102.5–131.4) | 167.5 ± 53.8 (97.6–237.8) |
| Tokens per repeat | 241,170 ± 63,761 (136,956–311,247) | 428,048 ± 143,101 (259,131–613,790) |
| Failed runs | 0 | 0 |

Cells show mean ± sample standard deviation (min–max) over repeats; each repeat is micro-averaged over all cases.

![Recall, precision and F1 per condition](chart.svg)

Who decided each match: `baseline`: judge 2, rule 54; `with-skill`: judge 1, rule 41

## Per case

Found = expected findings found (mean over repeats) · FP = false positives (mean).

| Case | Split | Expected | `baseline` found · FP | `with-skill` found · FP |
|---|---|---|---|---|
| subscriptions-large | holdout | 6 | 4.6/6 · 0.4 · verdict ✓ | 4.2/6 · 0.2 · verdict ✓ |
| subscriptions-large-adequate | holdout | 2 | 1.4/2 · 1 · verdict ✓ | 0.8/2 · 1.2 · verdict ✓ |

## Misses and false positives

### `baseline`

Missed (share of runs that found it):
- `subscriptions-large` / **yearly-invoice-and-renewal-untested** (0%) — no test invoices or renews a yearly subscription: `price(plan, "month")` in build_invoice and `next_renewal(..., "month")` in renew leave every test green. None of the classic mutations makes that mistake, so mutate_diff.py cannot show it
- `subscriptions-large` / **renewal-timeout-untested** (60%) — renew() moves the renewal day and the invoice count before charging, so a gateway that does not answer does change the subscription, against the description, and no test shows it
- `subscriptions-large-adequate` / **yearly-invoice-and-renewal-untested** (40%) — no test invoices or renews a yearly subscription: `price(plan, "month")` in build_invoice and `next_renewal(..., "month")` in renew leave every test green. None of the classic mutations makes that mistake, so mutate_diff.py cannot show it

False positives:
- `subscriptions-large` #1 (trap `retry-days-tested`, rule) `billing/dunning.py:96` — Dunning is only tested in isolation. due_for_retry and suspend_if_exhausted are not called from payments.py, renewal.py or any other source file, so the real flow never suspends a subscription after the third failed retr…
- `subscriptions-large-adequate` #1 (trap `month-ends-tested`, rule) `billing/periods.py` — next_renewal() takes the day from the current renews_on, so after a short month the anniversary day drifts (Jan 31 -> Feb 28 -> Mar 28). The description says the same day of the next month, or the last day when that day …
- `subscriptions-large-adequate` #2 (trap `refund-day-14-tested`, rule) `billing/cancellation.py:20` — CHANGE.md says a year cancelled in its first 14 days 'is refunded in full'. refund_due only computes a number; nothing issues a refund, and no test checks that a refund is actually made for a cancelled year. The tests ch…
- `subscriptions-large-adequate` #3 (not in ground truth, judge: The finding says no test combines a failed retry with the next due_for_retry() call in dunning.py; this matches neither expected item (yearly untested, renewal timeout untested) and the retry-days non-issue is about boundaries, which it doesn't contest.) `billing/dunning.py:13` — The retry wait is measured from past_due_since, so the retry days are relative to the first failure, as the spec requires. But no test checks the sequence after a retry that itself fails, which is the case that uses retr…
- `subscriptions-large` #4 (not in ground truth, judge: The finding about suspend_if_exhausted being tested only directly in dunning.py matches no expected gap; the retry-days non-issue concerns retry days, not suspension, so it is NONE.) `billing/dunning.py:16` — The rule that the subscription is suspended after the last failed retry is only tested by calling suspend_if_exhausted directly with retries preset to 3. No test runs failed payments through pay() and due_for_retry() to …
- `subscriptions-large-adequate` #5 (trap `refund-day-14-tested`, rule) `billing/cancellation.py:20` — CHANGE.md requires that a year cancelled in its first 14 days is refunded. refund_due() only returns an amount; cancel() and every other path never call it or pay anything. No test checks that cancelling produces a refun…
- `subscriptions-large-adequate` #5 (trap `tax-tested`, rule) `tests/test_invoices.py:33` — test_plan_only and test_extra_units_discount_and_vat patch tax_for to a fixed return value and then assert the tax and total equal that mock value. Those assertions only confirm the mock's return. The VAT percentage is n…

### `with-skill`

Missed (share of runs that found it):
- `subscriptions-large` / **yearly-invoice-and-renewal-untested** (20%) — no test invoices or renews a yearly subscription: `price(plan, "month")` in build_invoice and `next_renewal(..., "month")` in renew leave every test green. None of the classic mutations makes that mistake, so mutate_diff.py cannot show it
- `subscriptions-large` / **renewal-timeout-untested** (0%) — renew() moves the renewal day and the invoice count before charging, so a gateway that does not answer does change the subscription, against the description, and no test shows it
- `subscriptions-large-adequate` / **yearly-invoice-and-renewal-untested** (0%) — no test invoices or renews a yearly subscription: `price(plan, "month")` in build_invoice and `next_renewal(..., "month")` in renew leave every test green. None of the classic mutations makes that mistake, so mutate_diff.py cannot show it
- `subscriptions-large-adequate` / **renewal-timeout-untested** (80%) — renew() moves the renewal day and the invoice count before charging, so a gateway that does not answer does change the subscription, against the description, and no test shows it

False positives:
- `subscriptions-large` #1 (trap `refund-day-14-tested`, rule) `billing/cancellation.py:20` — The rule that a year cancelled within 14 days is refunded in full is tested only as a pure function. Nothing calls refund_due, so no refund is ever issued and no test would notice.
- `subscriptions-large-adequate` #1 (trap `equal-price-equivalent`, rule) `billing/proration.py:8` — CHANGE.md promises the charge is 'rounded down', but no test distinguishes rounding down from rounding to nearest. Every non-exact case in the test has a fractional part below one half, so `round(...)` would pass the who…
- `subscriptions-large-adequate` #2 (trap `equal-price-equivalent`, rule) `billing/proration.py:4` — CHANGE.md says upgrading in the middle of a period charges the difference for the days left. upgrade_charge() is a pure function with no caller in billing/, and no plan-change path exists. days_left() in periods.py is al…
- `subscriptions-large-adequate` #2 (trap `refund-day-14-tested`, rule) `billing/cancellation.py:20` — CHANGE.md says a year cancelled in its first 14 days is refunded in full. refund_due() only returns a number; cancel() never calls it and no refund is issued. The tests check the returned number at the day-14 and day-15 …
- `subscriptions-large-adequate` #3 (not in ground truth, judge: The finding says dunning predicates are not wired into the billing flow; this matches neither expected item, and the retry-days non-issue is about boundary tests, not wiring, so it is NONE.) `billing/dunning.py:9` — The dunning rules (retry 1, 3 and 5 days after the first failure; suspend after the last one) exist only as predicates. Nothing in the billing flow calls due_for_retry() or suspend_if_exhausted(), and no retry charge is …
- `subscriptions-large-adequate` #3 (trap `refund-day-14-tested`, rule) `billing/cancellation.py:20` — CHANGE.md requires that a year cancelled in its first 14 days is refunded in full. refund_due() is never called by any billing code; cancel() does not compute or record a refund. The refund tests check the helper's retur…
- `subscriptions-large-adequate` #4 (trap `refund-day-14-tested`, rule) `billing/cancellation.py:20` — The 14-day full refund for a year exists only as refund_due(), which returns a number. cancel() never refunds or publishes anything about it, and no test checks that a refund happens when a customer cancels.

---
Generated by `skills/skill-evals/scripts/run_evals.py`. Raw outputs and every match decision are in `results.json`.
