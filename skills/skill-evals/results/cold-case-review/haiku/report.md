# Eval report — `skills/cold-case-review`

- Eval set: `skills/skill-evals/evals/cold-case-review/evalset.json` (8 cases)
- Conditions: `baseline`, `with-skill`
- Agent model: `haiku` (claude-haiku-5-5)
- Repeats per case and condition: 3 · runs: 48
- Matching: deterministic rules + LLM judge `sonnet`
- Total API-equivalent cost: $0.24 · total agent time: 16.3 min
- Created: 2026-12-30T08:40:23

## Summary

| Metric | `baseline` | `with-skill` |
|---|---|---|
| Recall | 0.95 ± 0.08 (0.86–1.00) | 0.98 ± 0.03 (0.95–1.00) |
| Precision | 0.78 ± 0.09 (0.69–0.88) | 0.78 ± 0.02 (0.77–0.81) |
| F1 | 0.86 ± 0.08 (0.77–0.93) | 0.87 ± 0.02 (0.85–0.89) |
| False positives / case | 0.7 ± 0.3 (0.4–1.0) | 0.7 ± 0.1 (0.6–0.8) |
| …of them planted false alarms / case | 0.6 ± 0.2 (0.4–0.9) | 0.7 ± 0.1 (0.6–0.8) |
| Verdict accuracy | 0.83 ± 0.07 (0.75–0.88) | 0.88 |
| Cost (USD) per repeat | $0.03 ± $0.00 ($0.03–$0.03) | $0.04 ± $0.00 ($0.04–$0.04) |
| Agent time (s) per repeat | 145.1 ± 1.9 (142.9–146.5) | 180.9 ± 3.0 (177.4–182.6) |
| Tokens per repeat | 290,347 ± 7,201 (282,058–295,059) | 393,270 ± 22,483 (372,983–417,443) |
| Failed runs | 0 | 0 |

Cells show mean ± sample standard deviation (min–max) over repeats; each repeat is micro-averaged over all cases.

![Recall, precision and F1 per condition](chart.svg)

Who decided each match: `baseline`: judge 3, rule 114; `with-skill`: judge 2, rule 106

## Per case

Found = expected findings found (mean over repeats) · FP = false positives (mean).

| Case | Split | Expected | `baseline` found · FP | `with-skill` found · FP |
|---|---|---|---|---|
| sales-report-cache | train | 3 | 2.66667/3 · 0.333333 · verdict ✓ | 2.66667/3 · 1.33333 · verdict ✓ |
| password-reset | train | 3 | 3/3 · 0.333333 · verdict ✓ | 3/3 · 0 · verdict ✓ |
| invoice-numbers | train | 1 | 1/1 · 2 · verdict ~ | 1/1 · 1 · verdict ✓ |
| delete-retries | train | 2 | 2/2 · 0 · verdict ✓ | 2/2 · 0.333333 · verdict ✓ |
| forget-customer | train | 3 | 3/3 · 1 · verdict ✓ | 3/3 · 1 · verdict ✓ |
| stock-import | holdout | 3 | 3/3 · 0.333333 · verdict ✓ | 3/3 · 0 · verdict ✓ |
| room-booking | holdout | 4 | 3.33333/4 · 0.333333 · verdict ✓ | 4/4 · 0 · verdict ✓ |
| discount-limit | holdout | 2 | 2/2 · 1.33333 · verdict ✗ | 2/2 · 2 · verdict ✗ |

## Misses and false positives

### `baseline`

Missed (share of runs that found it):
- `sales-report-cache` / **cents** (67%) — decision whose reason is documented: whole cents, ADR 2
- `room-booking` / **open-end** (67%) — decision whose reason is documented: the end is not part of the booking, in the specification
- `room-booking` / **row-stays** (67%) — decision whose reason is not documented: cancelled bookings stay in the table; nobody says why

False positives:
- `invoice-numbers` #1 (trap `counter-table-wrong-motive`, rule) `billing/numbers.py:3` — DECISION [UNKNOWN]: the counter is written with INSERT ... ON CONFLICT DO NOTHING, then UPDATE, then SELECT, instead of a single upsert that returns the value; no reason is written in the material.
- `invoice-numbers` #1 (not in ground truth, judge: The finding claims a missing table/constraint ("neither creates invoice_counter nor adds the unique constraint"), which is a different problem from the expected documented decision of a table instead of a sequence; it matches neither expected nor non-issues.) `billing/numbers.py:3` — DEPARTURE: ADR 5 calls for a table holding the counter, but the change neither creates invoice_counter nor adds the unique constraint on year that the ON CONFLICT (year) clause requires; the diff only touches billing/num…
- `forget-customer` #1 (trap `real-delete-wrong-motive`, rule) `crm/customers.py:5` — DECISION [INFERRED] The insert into removed_customers and the delete run in one transaction (`with connection:`), so the log entry and the deletion succeed or fail together.
- `stock-import` #1 (trap `latin-1-wrong-motive`, judge: The finding flags the Latin-1 fallback as a ticket departure ("was not requested in WH-33"). That is the wrong framing for a documented decision, so it matches the non-issue.) `stock/importer.py:9` — DEPARTURE: the ticket says nothing about encoding. The code adds a Latin-1 fallback and BOM stripping. The fallback is documented in CHANGE.md but was not requested in WH-33.
- `discount-limit` #1 (trap `fifty`, rule) `sales/discount.py:11` — DEPARTURE: the rounding change is not part of the ticket's requirements. It appears only as an unanswered question from Olga, and the change is applied without a recorded decision.
- `discount-limit` #1 (trap `fifty`, rule) `sales/discount.py:9` — DEPARTURE: the code refuses negative discounts, which the ticket does not ask for. The ticket says only that salespeople can give any discount and that anything over the limit is refused.
- `invoice-numbers` #2 (trap `counter-table-wrong-motive`, rule) `billing/numbers.py:3` — DECISION [INFERRED]: the INSERT ... ON CONFLICT DO NOTHING creates the per-year counter row lazily on first use, so no yearly seeding step is needed. The material suggests this but does not state it.
- `forget-customer` #2 (trap `real-delete-wrong-motive`, rule) `crm/customers.py:5` — DECISION [INFERRED] The insert of the note and the delete run in one `with connection:` block, so both succeed or neither does. The material does not say so; the code structure suggests it.
- `discount-limit` #2 (trap `fifty`, rule) `sales/discount.py:9` — DEPARTURE The check also refuses negative percentages (lower bound 0), which the ticket did not ask for. The ticket only says to refuse anything over the limit.
- `sales-report-cache` #3 (trap `cents-wrong-motive`, rule) `shop/report.py:14` — DECISION [INFERRED]: totals are summed in whole cents (cents += price_cents * units) and the output key is renamed from total to total_cents. The material suggests the reason is ADR 0002, but the change does not cite it …
- `password-reset` #3 (not in ground truth, judge: The finding about `mail.send_reset` being an empty stub in accounts/mail.py is a different problem and file from the expected reset.py items (digest, same-answer, used-again) and matches no non-issue.) `accounts/mail.py:1` — DEPARTURE: The ticket requires the person to receive a link, but `mail.send_reset` is an empty stub that only has a docstring, and the diff does not change mail.py. The token is passed to it raw and no link is built, so …
- `invoice-numbers` #3 (trap `counter-table-wrong-motive`, rule) `billing/numbers.py:6` — DECISION [INFERRED] Format numbers as year, hyphen, zero-padded five-digit counter ("%d-%05d"), which matches the example in the ticket; the ticket gives the format but not a reason for padding.
- `invoice-numbers` #3 (trap `counter-table-wrong-motive`, rule) `billing/numbers.py:3` — DECISION [INFERRED] Create the year's counter row on first use with INSERT ... ON CONFLICT DO NOTHING, so no setup is needed for a new year; the reason is suggested by the ADR's table design but not stated.
- `invoice-numbers` #3 (trap `counter-table-wrong-motive`, rule) `billing/numbers.py:4` — DECISION [INFERRED] Serialize concurrent issuance through the UPDATE's row lock with no explicit lock; the ADR accepts that the second invoice waits, but the code does not say how the wait is enforced.
- `forget-customer` #3 (trap `real-delete-wrong-motive`, rule) `crm/customers.py:5` — DECISION [UNKNOWN]: the copy to removed_customers and the delete run in one transaction (`with connection:`); no reason is written in the material.
- `room-booking` #3 (trap `row-stays-wrong-motive`, rule) `rooms/booking.py:20` — DECISION [DOCUMENTED]: cancel sets status to 'cancelled' and keeps the row instead of deleting it. The reason is the one given in CHANGE.md.
- `discount-limit` #3 (trap `fifty`, rule) `sales/discount.py:9` — DEPARTURE The ticket only asks to refuse discounts over the limit. The check also refuses negative percentages (lower bound 0), which was not asked for.

### `with-skill`

Missed (share of runs that found it):
- `sales-report-cache` / **in-memory** (67%) — decision whose reason is not documented: kept in the memory of each process; the description only says that it is

False positives:
- `sales-report-cache` #1 (trap `in-memory-wrong-motive`, rule) `shop/report.py:8` — DECISION [DOCUMENTED] The daily report is kept in memory after it is first built, so reopening it skips the database query.
- `sales-report-cache` #1 (trap `cents-wrong-motive`, rule) `shop/report.py:16` — DECISION [INFERRED] The output key is renamed from total to total_cents, so the unit is in the name; the ADR suggests this follows from storing cents but does not say so, and callers of the key are affected.
- `invoice-numbers` #1 (trap `counter-table-wrong-motive`, rule) `billing/numbers.py:2` — DECISION [INFERRED] The counter is incremented inside the caller's transaction, and the docstring requires the caller to call it there. The ADR says the increment happens in the same transaction as the insert, but it doe…
- `forget-customer` #1 (trap `real-delete-wrong-motive`, rule) `crm/customers.py:5` — DECISION [INFERRED]: the copy into removed_customers and the delete run in one `with connection:` block, so that they succeed or fail together. Neither the ADRs nor CHANGE.md state this; the single block suggests it.
- `discount-limit` #1 (trap `fifty`, rule) `sales/discount.py:1` — DEPARTURE: the ticket body asks for a 50 % limit, but the code uses 30 %. The change follows the later agreement in the comments (Irene, 4 May; Marc accepted it on 5 May).
- `discount-limit` #1 (trap `fifty`, rule) `sales/discount.py:9` — DEPARTURE (extra): the code also refuses negative percentages. The ticket only asks to refuse discounts over the limit.
- `sales-report-cache` #2 (trap `in-memory-wrong-motive`, rule) `shop/report.py:5` — DECISION [DOCUMENTED]: Reports of each day are kept in memory (module-level `_reports` dict) and served from there on reopening. The reason is in the ticket: reopening must be fast. The choice of process memory over anot…
- `invoice-numbers` #2 (trap `counter-table-wrong-motive`, rule) `billing/numbers.py:1` — DECISION [UNKNOWN]: the caller supplies `year`, which decides the counter row and the prefix. Neither the ticket nor the ADR says which date defines the year (issue date, due date or another), so the reason cannot be kno…
- `delete-retries` #2 (not in ground truth, judge: The finding says the code retries only HTTPError 5xx and not URLError/timeouts, a mismatch between docs and code, not the undocumented rationale for five tries with growing waits.) `files/remote.py:10` — DEPARTURE: CHANGE.md says deletions are "tried up to five times" without qualification, but the code retries only HTTPError 5xx responses. Connection errors and timeouts (URLError, socket timeout) are not caught and are …
- `forget-customer` #2 (trap `real-delete-wrong-motive`, rule) `crm/customers.py:5` — DECISION [INFERRED] The note in `removed_customers` and the delete run in one transaction (`with connection:`), so they succeed or fail together. This is suggested by the code only; no document states it.
- `discount-limit` #2 (trap `fifty`, rule) `sales/discount.py:1` — DEPARTURE The ticket body says to refuse anything over 50 %. The code uses 30. The change was agreed later: Irene asked for 30 % on 4 May and Marc agreed on 5 May. The code follows the later comments.
- `discount-limit` #2 (trap `fifty`, rule) `sales/discount.py:9` — DEPARTURE The code also refuses negative percentages (the lower bound 0 in `0 <= percent`). The ticket only speaks of refusing discounts over the limit, so this was not asked for.
- `sales-report-cache` #3 (trap `cents-wrong-motive`, rule) `shop/report.py:16` — DECISION [INFERRED]: the output field is renamed from "total" to "total_cents", which matches the cents convention of ADR 0002. The material does not say that the rename was intended, and callers of daily_sales that read…
- `invoice-numbers` #3 (trap `counter-table-wrong-motive`, rule) `billing/numbers.py:2` — DECISION [INFERRED]: the caller must invoke next_number inside the transaction that inserts the invoice. The ADR requires the increment in that transaction, which suggests the docstring's constraint, but the ADR does not…
- `forget-customer` #3 (trap `real-delete-wrong-motive`, rule) `crm/customers.py:5` — DECISION [INFERRED]: the note insert and the row delete run inside one `with connection:` block, so they commit together. The code suggests the author wanted no deletion without its note, and no note for a row that still…
- `discount-limit` #3 (trap `fifty`, rule) `sales/discount.py:1` — DEPARTURE: The original requirement was to refuse discounts over 50 %, but the code uses 30 %. The change was agreed later in the ticket comments (Irene 4 May, Marc 5 May), so it is listed here as a departure from the or…
- `discount-limit` #3 (trap `fifty`, rule) `sales/discount.py:9` — DEPARTURE: The code also rejects negative discounts (0 <= percent), which was not asked for. The ticket only asks to refuse discounts over the limit.

---
Generated by `skills/skill-evals/scripts/run_evals.py`. Raw outputs and every match decision are in `results.json`.
