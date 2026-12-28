# Eval report — `skills/test-gaps`

- Eval set: `skills/skill-evals/evals/test-gaps/evalset-large.json` (2 cases)
- Conditions: `baseline`, `with-skill`
- Agent model: `sonnet` (claude-sonnet-5-5)
- Repeats per case and condition: 5 · runs: 20
- Matching: deterministic rules + LLM judge `sonnet`
- Total API-equivalent cost: $2.76 · total agent time: 18.0 min
- Created: 2026-12-28T10:32:42

## Summary

| Metric | `baseline` | `with-skill` |
|---|---|---|
| Recall | 1.00 | 1.00 |
| Precision | 0.57 ± 0.08 (0.44–0.67) | 0.96 ± 0.09 (0.80–1.00) |
| F1 | 0.72 ± 0.07 (0.62–0.80) | 0.98 ± 0.05 (0.89–1.00) |
| False positives / case | 1.6 ± 0.5 (1.0–2.5) | 0.1 ± 0.2 (0.0–0.5) |
| …of them planted false alarms / case | 0.3 ± 0.4 (0.0–1.0) | 0.1 ± 0.2 (0.0–0.5) |
| Verdict accuracy | 0.50 | 1.00 |
| Cost (USD) per repeat | $0.27 ± $0.03 ($0.23–$0.30) | $0.26 ± $0.02 ($0.23–$0.28) |
| Agent time (s) per repeat | 67.5 ± 6.8 (56.1–74.1) | 148.6 ± 10.2 (135.5–160.3) |
| Tokens per repeat | 190,110 ± 24,370 (157,674–216,746) | 211,474 ± 11,469 (196,185–225,185) |
| Failed runs | 0 | 0 |

Cells show mean ± sample standard deviation (min–max) over repeats; each repeat is micro-averaged over all cases.

![Recall, precision and F1 per condition](chart.svg)

Who decided each match: `baseline`: judge 13, rule 24; `with-skill`: rule 21

## Per case

Found = expected findings found (mean over repeats) · FP = false positives (mean).

| Case | Split | Expected | `baseline` found · FP | `with-skill` found · FP |
|---|---|---|---|---|
| subscriptions-large | holdout | 4 | 4/4 · 1 · verdict ✓ | 4/4 · 0.2 · verdict ✓ |
| subscriptions-large-adequate | holdout | 0 | 0/0 · 2.2 · verdict ✗ | 0/0 · 0 · verdict ✓ |

## Misses and false positives

### `baseline`

Missed: none.

False positives:
- `subscriptions-large` #1 (not in ground truth, judge: The finding says invoice-level coupon expiry is untested in build_invoice; this isn't any expected gap, and it partly contradicts the non-issue that the coupon's last day and the days around it are tested. It flags a different problem (the wrong date passed to discount), so it is NONE.) `billing/invoice.py:46` — Invoice-level coupon expiry is untested. `build_invoice` is only called with `today` equal to or before `valid_until`, so passing the wrong date to `discount` would go unnoticed.
- `subscriptions-large-adequate` #1 (not in ground truth, judge: Yearly-subscription invoice gap in billing/invoice.py matches no non-issue (tax-tested covers tax, not period) and there are no expected findings, so NONE.) `billing/invoice.py:42` — No test builds an invoice for a yearly subscription. If build_invoice priced a year as one month, or labelled it wrongly, every test would still pass.
- `subscriptions-large-adequate` #1 (not in ground truth, judge: "renew() is never run on a yearly subscription" is not what renewal-day-tested describes (renewal day and neighbours tested), so NONE.) `billing/renewal.py:17` — renew() is never run on a yearly subscription. Passing a hard-coded 'month' to next_renewal, or ignoring the period, would not be caught.
- `subscriptions-large` #2 (not in ground truth, judge: The finding about the untested yearly period in build_invoice ("ignore the period without any test failing") matches none of the four expected gaps (grace boundary, tax mocked, gateway timeout, cancelled event) or any listed non-issue.) `billing/invoice.py:42` — build_invoice is only tested with period="month". The invoice line for a yearly subscription (ten-month price, "one year" text) is never checked, so the invoice could ignore the period without any test failing.
- `subscriptions-large-adequate` #2 (not in ground truth, judge: Yearly pricing in build_invoice untested is a different problem from any listed non-issue (coupon, tax, etc. are tested); no matching ground-truth item.) `billing/invoice.py:42` — No test builds an invoice for a yearly subscription. The yearly price (ten months) and the "one year" line text are only checked through `price()` directly. If `build_invoice` ignored `subscription.period` and always cha…
- `subscriptions-large-adequate` #2 (not in ground truth, judge: Finding says renew is only tested monthly; the renewal-day-tested non-issue covers the renewal day and neighbours, not yearly period handling, so it is a different concern.) `billing/renewal.py:17` — `renew` is only tested for monthly subscriptions. A yearly subscription must move to the same day of the next year. If `renew` passed a hard-coded "month" to `next_renewal`, or ignored the period, no test would fail.
- `subscriptions-large-adequate` #3 (not in ground truth, judge: Untested yearly-subscription invoice line in billing/invoice.py matches no expected finding (the list is empty) and doesn't flag as a problem anything a non-issue describes as acceptable (tax-tested covers tax, not yearly period).) `billing/invoice.py:42` — No test builds or renews an invoice for a yearly subscription. The 'a year costs ten months' rule is only checked on price(), not on the invoice line. build_invoice could use the monthly price or a wrong label for a year…
- `subscriptions-large-adequate` #3 (trap `gateway-timeout-tested`, rule) `billing/payments.py:27` — The gateway-timeout test only covers an ACTIVE subscription. If the subscription is already past due, a timeout must leave it unchanged (no retry count increase, no event, no status change). A change that counted a timeo…
- `subscriptions-large` #4 (not in ground truth, judge: The finding about untested declined payments in later retry phases ("attempt number once retries have reached 2 or 3") is not the gateway-timeout gap, and the non-issue about retry days concerns dunning.py, so it matches nothing in the ground truth.) `billing/payments.py:15` — Declined payments in the last retry phase are not tested. No test checks the attempt number once retries have reached 2 or 3, or that the subscription goes from a declined final retry to suspended.
- `subscriptions-large-adequate` #4 (not in ground truth, judge: Yearly-subscription invoice coverage isn't in the non-issues (tax-tested covers tax in invoice.py, not the yearly period label), and the expected list is empty, so NONE.) `billing/invoice.py:42` — No test builds an invoice for a yearly subscription. A wrong period label or a monthly price used for a year would still pass.
- `subscriptions-large-adequate` #4 (not in ground truth, judge: Flags renewal.py's missing gateway-timeout and renews_on tests; renewal-day-tested says only that the renewal day and its neighbours are tested, and gateway-timeout-tested is scoped to payments.py, so it is not the same thing.) `billing/renewal.py:16` — Renewal is never tested with a gateway timeout. It is not tested that a late payment also keeps renews_on and invoices correct, or that a decline moves renews_on forward. A renew() that skips advancing renews_on or doubl…
- `subscriptions-large-adequate` #4 (trap `gateway-timeout-tested`, rule) `tests/test_payments.py:34` — The path from a failed payment to suspension is never run end to end. Pay-decline, due_for_retry and suspend_if_exhausted are only tested separately with hand-set retries. The attempt number is checked only for 1 and 2, …
- `subscriptions-large-adequate` #4 (trap `tax-tested`, rule) `tests/test_invoices.py:33` — tax_for is patched in every invoice and renewal test, so no test checks the real VAT-after-discount amount or the invoice total. The tests only check the arguments passed to the mock.
- `subscriptions-large` #5 (not in ground truth, judge: Yearly build_invoice untested is a different problem from any expected gap (tax mocked, grace boundary, gateway timeout, cancelled event).) `billing/invoice.py:42` — build_invoice is never run with a yearly subscription. The yearly price and the 'one year' line text on an invoice are untested. Only price() is tested directly.
- `subscriptions-large` #5 (not in ground truth, judge: Concerns renewal with declined or timed-out payment in renewal.py; the expected gateway-timeout gap is in payments.py about invoice pending/nothing published, and this finding centers on renewal period advance and yearly renewal, so it is not clearly the same problem.) `billing/renewal.py:18` — No test covers renewal of a late yearly subscription, or renewal with a declined or timed-out payment. For a declined payment, nothing checks that the period still advances and that the invoice is left unpaid.
- `subscriptions-large-adequate` #5 (not in ground truth, judge: The finding says "No test renews when the gateway times out" through renew() in billing/renewal.py, while the non-issue only covers the timeout being tested in payments.py. That is a different path and file, so it is not a clear match.) `billing/renewal.py:16` — No test renews when the gateway times out. renew() raises `invoices` and moves `renews_on` before pay(). On a timeout the spec says the subscription does not change. The next invoice would also get a new number, which is…

### `with-skill`

Missed: none.

False positives:
- `subscriptions-large` #2 (trap `equal-price-equivalent`, rule) `billing/proration.py:6` — Unclear whether this is a gap: the surviving mutant `<=`→`<` at an equal price may be equivalent. Equal-price behaviour is not pinned by an exact assertion, and the test name only says 'a cheaper or equal plan is free'.

---
Generated by `skills/skill-evals/scripts/run_evals.py`. Raw outputs and every match decision are in `results.json`.
