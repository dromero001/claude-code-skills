# Eval report — `skills/test-gaps`

- Eval set: `skills/skill-evals/evals/test-gaps/evalset-large-corrected.json` (2 cases)
- Conditions: `baseline`, `with-skill`
- Agent model: `sonnet` (claude-sonnet-5-5)
- Repeats per case and condition: 5 · runs: 20
- Matching: deterministic rules + LLM judge `sonnet`
- Total API-equivalent cost: $2.66 · total agent time: 18.0 min
- Created: 2026-12-28T10:32:42 · rescored 2026-12-28T10:50:17

## Summary

| Metric | `baseline` | `with-skill` |
|---|---|---|
| Recall | 0.70 ± 0.07 (0.62–0.75) | 0.50 |
| Precision | 0.88 ± 0.11 (0.75–1.00) | 0.96 ± 0.09 (0.80–1.00) |
| F1 | 0.78 ± 0.07 (0.71–0.86) | 0.66 ± 0.02 (0.62–0.67) |
| False positives / case | 0.4 ± 0.4 (0.0–1.0) | 0.1 ± 0.2 (0.0–0.5) |
| …of them planted false alarms / case | 0.3 ± 0.4 (0.0–1.0) | 0.1 ± 0.2 (0.0–0.5) |
| Verdict accuracy | 1.00 | 0.50 |
| Cost (USD) per repeat | $0.27 ± $0.03 ($0.23–$0.30) | $0.26 ± $0.02 ($0.23–$0.28) |
| Agent time (s) per repeat | 67.5 ± 6.8 (56.1–74.1) | 148.6 ± 10.2 (135.5–160.3) |
| Tokens per repeat | 190,110 ± 24,370 (157,674–216,746) | 211,474 ± 11,469 (196,185–225,185) |
| Failed runs | 0 | 0 |

Cells show mean ± sample standard deviation (min–max) over repeats; each repeat is micro-averaged over all cases.

![Recall, precision and F1 per condition](chart.svg)

Who decided each match: `baseline`: judge 1, rule 36; `with-skill`: rule 21

## Per case

Found = expected findings found (mean over repeats) · FP = false positives (mean).

| Case | Split | Expected | `baseline` found · FP | `with-skill` found · FP |
|---|---|---|---|---|
| subscriptions-large | holdout | 6 | 4.4/6 · 0.2 · verdict ✓ | 4/6 · 0.2 · verdict ✓ |
| subscriptions-large-adequate | holdout | 2 | 1.2/2 · 0.6 · verdict ✓ | 0/2 · 0 · verdict ✗ |

## Misses and false positives

### `baseline`

Missed (share of runs that found it):
- `subscriptions-large` / **yearly-invoice-and-renewal-untested** (40%) — no test invoices or renews a yearly subscription: `price(plan, "month")` in build_invoice and `next_renewal(..., "month")` in renew leave every test green. None of the classic mutations makes that mistake, so mutate_diff.py cannot show it
- `subscriptions-large` / **renewal-timeout-untested** (0%) — renew() moves the renewal day and the invoice count before charging, so a gateway that does not answer does change the subscription, against the description, and no test shows it
- `subscriptions-large-adequate` / **yearly-invoice-and-renewal-untested** (80%) — no test invoices or renews a yearly subscription: `price(plan, "month")` in build_invoice and `next_renewal(..., "month")` in renew leave every test green. None of the classic mutations makes that mistake, so mutate_diff.py cannot show it
- `subscriptions-large-adequate` / **renewal-timeout-untested** (40%) — renew() moves the renewal day and the invoice count before charging, so a gateway that does not answer does change the subscription, against the description, and no test shows it

False positives:
- `subscriptions-large` #1 (not in ground truth, judge: Finding about invoice-level coupon expiry in build_invoice being untested matches no expected item, and the non-issue 'coupon-last-day-tested' covers coupon boundary tests in coupons.py, not this invoice-level gap; so NONE.) `billing/invoice.py:46` — Invoice-level coupon expiry is untested. `build_invoice` is only called with `today` equal to or before `valid_until`, so passing the wrong date to `discount` would go unnoticed.
- `subscriptions-large-adequate` #3 (trap `gateway-timeout-tested`, rule) `billing/payments.py:27` — The gateway-timeout test only covers an ACTIVE subscription. If the subscription is already past due, a timeout must leave it unchanged (no retry count increase, no event, no status change). A change that counted a timeo…
- `subscriptions-large-adequate` #4 (trap `gateway-timeout-tested`, rule) `tests/test_payments.py:34` — The path from a failed payment to suspension is never run end to end. Pay-decline, due_for_retry and suspend_if_exhausted are only tested separately with hand-set retries. The attempt number is checked only for 1 and 2, …
- `subscriptions-large-adequate` #4 (trap `tax-tested`, rule) `tests/test_invoices.py:33` — tax_for is patched in every invoice and renewal test, so no test checks the real VAT-after-discount amount or the invoice total. The tests only check the arguments passed to the mock.

### `with-skill`

Missed (share of runs that found it):
- `subscriptions-large` / **yearly-invoice-and-renewal-untested** (0%) — no test invoices or renews a yearly subscription: `price(plan, "month")` in build_invoice and `next_renewal(..., "month")` in renew leave every test green. None of the classic mutations makes that mistake, so mutate_diff.py cannot show it
- `subscriptions-large` / **renewal-timeout-untested** (0%) — renew() moves the renewal day and the invoice count before charging, so a gateway that does not answer does change the subscription, against the description, and no test shows it
- `subscriptions-large-adequate` / **yearly-invoice-and-renewal-untested** (0%) — no test invoices or renews a yearly subscription: `price(plan, "month")` in build_invoice and `next_renewal(..., "month")` in renew leave every test green. None of the classic mutations makes that mistake, so mutate_diff.py cannot show it
- `subscriptions-large-adequate` / **renewal-timeout-untested** (0%) — renew() moves the renewal day and the invoice count before charging, so a gateway that does not answer does change the subscription, against the description, and no test shows it

False positives:
- `subscriptions-large` #2 (trap `equal-price-equivalent`, rule) `billing/proration.py:6` — Unclear whether this is a gap: the surviving mutant `<=`→`<` at an equal price may be equivalent. Equal-price behaviour is not pinned by an exact assertion, and the test name only says 'a cheaper or equal plan is free'.

---
Generated by `skills/skill-evals/scripts/run_evals.py`. Raw outputs and every match decision are in `results.json`.
