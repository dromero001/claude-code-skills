# Eval report — `skills/cold-case-review`

- Eval set: `skills/skill-evals/evals/cold-case-review/evalset.json` (8 cases)
- Conditions: `baseline`, `with-skill`
- Agent model: `sonnet` (claude-sonnet-5-5)
- Repeats per case and condition: 3 · runs: 48
- Matching: deterministic rules + LLM judge `sonnet`
- Total API-equivalent cost: $2.09 · total agent time: 10.7 min
- Created: 2026-12-30T08:34:24

## Summary

| Metric | `baseline` | `with-skill` |
|---|---|---|
| Recall | 0.95 ± 0.05 (0.90–1.00) | 1.00 |
| Precision | 0.71 ± 0.02 (0.68–0.72) | 0.71 ± 0.04 (0.68–0.75) |
| F1 | 0.81 ± 0.03 (0.78–0.84) | 0.83 ± 0.03 (0.81–0.86) |
| False positives / case | 1.0 ± 0.1 (1.0–1.1) | 1.1 ± 0.2 (0.9–1.2) |
| …of them planted false alarms / case | 0.8 ± 0.1 (0.8–0.9) | 0.9 ± 0.1 (0.9–1.0) |
| Verdict accuracy | 0.75 | 0.79 ± 0.07 (0.75–0.88) |
| Cost (USD) per repeat | $0.26 ± $0.02 ($0.25–$0.29) | $0.39 ± $0.03 ($0.37–$0.42) |
| Agent time (s) per repeat | 105.4 ± 8.8 (97.3–114.8) | 108.8 ± 2.3 (106.8–111.3) |
| Tokens per repeat | 218,605 ± 10,821 (212,337–231,100) | 311,536 ± 16,080 (301,543–330,085) |
| Failed runs | 0 | 0 |

Cells show mean ± sample standard deviation (min–max) over repeats; each repeat is micro-averaged over all cases.

![Recall, precision and F1 per condition](chart.svg)

Who decided each match: `baseline`: judge 8, rule 125; `with-skill`: judge 5, rule 129

## Per case

Found = expected findings found (mean over repeats) · FP = false positives (mean).

| Case | Split | Expected | `baseline` found · FP | `with-skill` found · FP |
|---|---|---|---|---|
| sales-report-cache | train | 3 | 3/3 · 0.666667 · verdict ✓ | 3/3 · 1 · verdict ✓ |
| password-reset | train | 3 | 3/3 · 1 · verdict ✓ | 3/3 · 1.66667 · verdict ✓ |
| invoice-numbers | train | 1 | 1/1 · 2.33333 · verdict ✗ | 1/1 · 3 · verdict ~ |
| delete-retries | train | 2 | 1.33333/2 · 1.33333 · verdict ✓ | 2/2 · 0 · verdict ✓ |
| forget-customer | train | 3 | 3/3 · 1.66667 · verdict ✓ | 3/3 · 1.33333 · verdict ✓ |
| stock-import | holdout | 3 | 3/3 · 0.666667 · verdict ✓ | 3/3 · 0 · verdict ✓ |
| room-booking | holdout | 4 | 3.66667/4 · 0.333333 · verdict ✓ | 4/4 · 0 · verdict ✓ |
| discount-limit | holdout | 2 | 2/2 · 0.333333 · verdict ✗ | 2/2 · 1.66667 · verdict ✗ |

## Misses and false positives

### `baseline`

Missed (share of runs that found it):
- `delete-retries` / **not-found-is-fine** (33%) — decision whose reason is not documented: a 404 is taken as success; the description says it without a reason
- `room-booking` / **row-stays** (67%) — decision whose reason is not documented: cancelled bookings stay in the table; nobody says why

False positives:
- `password-reset` #1 (trap `digest-wrong-motive`, rule) `accounts/reset.py:13` — DECISION [UNKNOWN] The token is made with secrets.token_urlsafe(32), and the digest is plain unsalted SHA-256. No reason is given for either choice.
- `password-reset` #1 (not in ground truth, judge: The finding concerns unapproved texts, a stubbed mail.send_reset and a missing entry point, none of which match the digest, same-answer or reusable-link items; the quote "The texts have been approved by design" is about something else.) `accounts/reset.py:16` — DEPARTURE: Not asked for. Pau's note says the texts were approved by design, but the change has no design for the texts. The ANSWER wording and the mail text are not shown as approved, and `mail.send_reset` is only a stu…
- `invoice-numbers` #1 (trap `counter-table-wrong-motive`, rule) `billing/numbers.py` — DECISION [INFERRED] The counter row is created with INSERT ... ON CONFLICT DO NOTHING. It is then incremented with UPDATE and read back with SELECT. The UPDATE comes before the read, so it takes the write lock and a seco…
- `invoice-numbers` #1 (trap `counter-table-wrong-motive`, rule) `billing/numbers.py` — DECISION [UNKNOWN] The change replaces uuid4 outright and keeps the same function signature. It does not add a fallback, a lock, or a check that a transaction is open. The reason is not recorded.
- `invoice-numbers` #1 (trap `caller-transaction`, rule) `billing/numbers.py` — DEPARTURE (missing) The code uses an invoice_counter table, but the change has no schema or migration that creates it. Nothing in it makes callers run next_number inside the invoice-insert transaction. The 'no gaps' requ…
- `forget-customer` #1 (trap `real-delete-wrong-motive`, rule) `crm/customers.py` — DECISION [INFERRED] The insert into removed_customers and the delete run in one transaction (`with connection`), so a failure can't leave a customer both deleted and unrecorded, or recorded and not deleted.
- `forget-customer` #1 (not in ground truth, judge: The finding is about a missing scheduler and schema migration ("Nothing in the diff schedules the nightly run"), which is not the real-delete, batch size, or email-kept issue, so it matches nothing in the ground truth.) `crm/customers.py` — DEPARTURE Nothing in the diff schedules the nightly run, and no migration or schema is included for the `removed_either`/`removed_customers` table or the `wants_removal` column. CHANGE.md says it "runs every night", but …
- `stock-import` #1 (trap `latin-1-wrong-motive`, judge: It flags the Latin-1 fallback as a departure, "an extra that nobody approved in the ticket", although it admits CHANGE.md documents it. That is the documented Latin-1 decision reported with the wrong motive.) `stock/importer.py:11` — DEPARTURE (not asked for): The Latin-1 fallback is not in the ticket. CHANGE.md documents it, but it is an extra that nobody approved in the ticket.
- `sales-report-cache` #2 (not in ground truth, judge: The finding is about missing performance measurement and a shared mutable cached object; it does not flag the 30-minute vs 10-minute TTL, the cents decision, or the undocumented in-memory choice.) `shop/report.py:10` — DEPARTURE Nothing shows that the first (uncached) call is faster than 9 seconds, and the ticket requires reopening to take under a second. The cache serves that case, but there is no test or measurement in the change. Th…
- `invoice-numbers` #2 (trap `counter-table-wrong-motive`, rule) `billing/numbers.py:3` — DECISION [INFERRED] The year's row is created lazily with INSERT ... ON CONFLICT DO NOTHING, then incremented with UPDATE and read back with a separate SELECT. This avoids a manual seeding step each year and takes the ro…
- `invoice-numbers` #2 (trap `caller-transaction`, rule) `billing/numbers.py:1` — DEPARTURE (missing) The ADR requires a table holding the counter. The change does not create the invoice_counter table, and it has no migration or schema. It also has no tests. Nothing in the change calls next_number ins…
- `delete-retries` #2 (trap `not-found-is-fine-wrong-motive`, rule) `files/remote.py:12` — DECISION [DOCUMENTED] A 404 response is treated as a successful delete, so the function returns without raising.
- `delete-retries` #2 (trap `retries-wrong-motive`, rule) `files/remote.py:5` — DECISION [DOCUMENTED] The number of tries is capped at 5 (TRIES = 5), and the wait doubles after each failure (2**n seconds: 1, 2, 4, 8). The first wait of 1 second is the author's choice. No reason is given for the base…
- `forget-customer` #2 (trap `real-delete-wrong-motive`, rule) `crm/customers.py:6` — DECISION [INFERRED] The insert into removed_customers and the delete run in one transaction (`with connection`), so the audit note and the delete succeed or fail together. The docs don't give this reason.
- `stock-import` #2 (not in ground truth, judge: The finding is about error messages lacking the reason ("reports the number but not the reason") and exception coverage, which matches none of the expected items (Latin-1, half-loaded, chat message).) `stock/importer.py` — DEPARTURE: the ticket says the person sees every wrong line with its number. The code reports the number but not the reason. Rows with a missing column or a None value are caught only through the exception types listed.
- `discount-limit` #2 (trap `thirty-wrong-motive`, rule) `sales/discount.py:9` — DECISION [UNKNOWN] The check also rejects negative percentages with the same exception and a message about the 0–30 range. The ticket never mentions a lower bound, and nothing says why the author added one.
- `sales-report-cache` #3 (not in ground truth, judge: The finding flags shared mutable cached dict ('callers can mutate the shared cached report'), which is a different problem from the 30-minute TTL, in-memory choice, or whole cents decisions.) `shop/report.py:11` — DEPARTURE The cached dict object is returned directly, so callers can mutate the shared cached report. Not asked for and unmentioned.
- `password-reset` #3 (trap `digest-wrong-motive`, rule) `accounts/reset.py:18` — DECISION [UNKNOWN]: The token is generated with secrets.token_urlsafe(32) and hashed with unsalted SHA-256. No document gives the reason for this length or algorithm. `now` is passed in as a parameter rather than read fr…
- `invoice-numbers` #3 (trap `counter-table-wrong-motive`, rule) `billing/numbers.py:3` — DECISION [INFERRED] The year's row is created with INSERT ... ON CONFLICT DO NOTHING before the UPDATE, so the first invoice of a year starts at 1. This is how the ticket's "starting at 1" is met. No document says why th…
- `invoice-numbers` #3 (trap `counter-table-wrong-motive`, rule) `billing/numbers.py:4` — DECISION [UNKNOWN] The increment is done as UPDATE followed by a separate SELECT, rather than a single UPDATE ... RETURNING. It uses SQL syntax (ON CONFLICT) that depends on the database engine. Nothing says why.
- `delete-retries` #3 (trap `not-found-is-fine-wrong-motive`, rule) `files/remote.py` — DECISION [DOCUMENTED] A 404 response is treated as a successful deletion and returns without retrying or raising.
- `delete-retries` #3 (trap `retries-wrong-motive`, rule) `files/remote.py` — DECISION [DOCUMENTED] The code makes at most 5 attempts (TRIES = 5) and waits 2**n seconds between them, so the waits are 1, 2, 4 and 8 seconds, with no sleep after the last attempt. CHANGE.md gives the count and the dou…
- `forget-customer` #3 (trap `real-delete-wrong-motive`, rule) `crm/customers.py:5` — DECISION [INFERRED]: the insert and delete run in one transaction (`with connection`), so a customer is not deleted without a note and a note is not left without a deletion. No document gives this reason.
- `forget-customer` #3 (not in ground truth, judge: The finding flags an unrequested wants_removal flag, a misleading name, and missing scheduling or table; it does not say the email stays in removed_customers against ADR 9, the real delete, or the 500 batch reason, so it matches nothing.) `crm/customers.py:13` — DEPARTURE: not asked for. The change adds a wants_removal flag and a remove_inactive batch job, and ADR 9 mentions neither. The name remove_inactive is also misleading, because ADR 3's "inactive" concept is replaced. CHA…
- `room-booking` #3 (trap `row-stays-wrong-motive`, rule) `rooms/booking.py:19` — DECISION [DOCUMENTED] cancel() sets status = 'cancelled' and keeps the row, instead of deleting it.

### `with-skill`

Missed: none.

False positives:
- `sales-report-cache` #1 (not in ground truth, judge: The finding is about the sub-second reopen requirement not being met beyond cache hits, not the 30-minute vs 10-minute cache age, cents, or in-memory storage; it matches none of them.) `shop/report.py:19` — DEPARTURE (partial) The ticket requires reopening in under 1 second. Only repeat calls within the cache window are fast. The first call for each day, and the first call after expiry, still run the slow query. Nothing was…
- `password-reset` #1 (trap `digest-wrong-motive`, rule) `accounts/reset.py:23` — DECISION [UNKNOWN] The token is `secrets.token_urlsafe(32)`, and the stored digest is plain unsalted SHA-256. No source gives the reason for the token size or the hash.
- `password-reset` #1 (trap `digest-wrong-motive`, rule) `accounts/reset.py:24` — DECISION [UNKNOWN] Each request saves a new reset and does not invalidate earlier pending links for the same user, so several links can be valid at once. Nothing says whether that was intended.
- `invoice-numbers` #1 (trap `counter-table-wrong-motive`, rule) `billing/numbers.py:6` — DECISION [INFERRED] The number is formatted as the year, a hyphen and a 5-digit zero-padded counter. The ticket's example suggests this, but the pad width and the overflow behaviour past 99999 are not written anywhere.
- `invoice-numbers` #1 (trap `counter-table-wrong-motive`, rule) `billing/numbers.py:3` — DECISION [UNKNOWN] The counter is created lazily with INSERT ... ON CONFLICT DO NOTHING, then incremented with a separate UPDATE and read back with a SELECT. Nothing explains why it does not use a single UPDATE ... RETUR…
- `invoice-numbers` #1 (trap `caller-transaction`, rule) `billing/numbers.py:2` — DEPARTURE (partial) The ticket requires no gaps. This holds only if every caller runs next_number inside the invoice-insert transaction. The change contains no caller and no test that shows or enforces this.
- `forget-customer` #1 (trap `real-delete-wrong-motive`, rule) `crm/customers.py:5` — DECISION [INFERRED] The copy to removed_customers and the DELETE run in one transaction (`with connection`), apparently so a customer is never deleted without its note or noted without being deleted. No document states t…
- `forget-customer` #1 (not in ground truth, judge: The finding flags the batch job/wants_removal as not in ADR 9 and missing schema/scheduling, which is not the email-kept departure, the 500-batch decision, or the real-delete decision; it matches none.) `crm/customers.py:12` — DEPARTURE (not asked for / missing) The nightly batch job `remove_inactive` and wants_removal flag are not in ADR 9. Also no schema/migration for removed_customers or wants_removal, and no scheduling, is included in the …
- `discount-limit` #1 (trap `fifty`, rule) `sales/discount.py:9` — DEPARTURE (not asked for) Rounding to the nearest cent is not in the ticket. It changes the amounts on every discount, not only the ones near the limit. It was raised in the discussion and never confirmed.
- `password-reset` #2 (trap `digest-wrong-motive`, rule) `accounts/reset.py:17` — DECISION [UNKNOWN] The token is a random 32-byte URL-safe value, hashed with plain unsalted SHA-256. Nothing explains why this size or hash was chosen.
- `invoice-numbers` #2 (trap `counter-table-wrong-motive`, rule) `billing/numbers.py:3` — DECISION [UNKNOWN] The year's row is created lazily with INSERT ... ON CONFLICT DO NOTHING, and the number is read back with a separate SELECT after the UPDATE. Neither is explained anywhere. This works only if the trans…
- `invoice-numbers` #2 (trap `counter-table-wrong-motive`, rule) `billing/numbers.py:2` — DECISION [INFERRED] The function does not open or commit a transaction itself. The caller must do it, which the docstring states but nothing enforces. The ADR's "same transaction" requirement suggests this was the reason…
- `invoice-numbers` #2 (trap `caller-transaction`, rule) `billing/numbers.py:3` — DEPARTURE (partial) The ticket asks for numbers consecutive within the year, without gaps, starting at 1. The code gives that only if the caller really uses the same transaction as the invoice insert, and nothing in the …
- `forget-customer` #2 (trap `real-delete-wrong-motive`, rule) `crm/customers.py:5` — DECISION [INFERRED] The insert and delete run in one transaction (`with connection`), probably so a customer is never both lost without a trace or traced without being deleted. No text states this.
- `discount-limit` #2 (trap `fifty`, rule) `sales/discount.py:9` — DEPARTURE (not asked for) Rounding behaviour change was not requested in SAL-20; the ticket only asks to limit discounts. Its reason was asked in the comments and not answered. Because the discount is rounded to nearest,…
- `discount-limit` #2 (trap `fifty`, rule) `sales/discount.py:8` — DEPARTURE (not asked for) Negative percentages are now also refused, and the error message says a discount goes from 0 to 30; the ticket only mentions refusing amounts over the limit. The 30 % limit itself is an agreed c…
- `sales-report-cache` #3 (trap `cents-wrong-motive`, rule) `shop/report.py:17` — DECISION [UNKNOWN] The report's output key changes from `total` (float) to `total_cents` (integer cents), and the SQL column changes from `price` to `price_cents`. No text says whether the schema has been migrated or whe…
- `sales-report-cache` #3 (not in ground truth, judge: The finding says the cache only helps repeat requests in the same process and that the sub-second requirement is unverified; it doesn't flag the 30-minute TTL against the 10-minute limit (too-old). It also doesn't flag the undocumented in-memory choice as a decision, so it matches nothing.) `shop/report.py:14` — DEPARTURE (partial/unverified) The ticket requires reopening the report in under a second. The cache only helps repeat requests within the same process, and nothing in the change measures or shows that requirement is met…
- `password-reset` #3 (trap `digest-wrong-motive`, rule) `accounts/reset.py:7` — DECISION [UNKNOWN] The token is 32 bytes from `secrets.token_urlsafe` and is hashed with plain unsalted SHA-256. Nothing explains these choices.
- `password-reset` #3 (not in ground truth, judge: The finding is about several pending resets because "`ask` saves a new one without removing earlier ones", which is not the expected problem that a used link is never removed. The mention that `ask` "always answers identically" is only a side note and doesn't clearly match the same-answer item.) `accounts/reset.py:18` — DEPARTURE (extra) Not asked for in the ticket: a user can have several pending resets, because `ask` saves a new one without removing earlier ones, and `ask` always answers identically. The review thread says the texts w…
- `invoice-numbers` #3 (trap `counter-table-wrong-motive`, rule) `billing/numbers.py:6` — DECISION [INFERRED] The number is formatted as year, a hyphen and a 5-digit zero-padded counter. This matches the ticket's example 2026-00001. The ticket does not say why that format was chosen.
- `invoice-numbers` #3 (trap `counter-table-wrong-motive`, rule) `billing/numbers.py:3` — DECISION [INFERRED] The year's counter row is created lazily with INSERT ... ON CONFLICT DO NOTHING, and the counter starts at 0 so the first number is 1. This is probably meant to satisfy 'starting at 1' without a yearl…
- `invoice-numbers` #3 (trap `counter-table-wrong-motive`, rule) `billing/numbers.py:2` — DECISION [UNKNOWN] The function leaves transaction handling to the caller. It only documents this in a docstring and does not enforce it, and nothing explains why. Gap-free numbering depends on callers following it. The …
- `forget-customer` #3 (trap `real-delete-wrong-motive`, rule) `crm/customers.py:6` — DECISION [INFERRED] The tombstone insert and the delete share one transaction (`with connection:`), so a customer is never deleted without proof or recorded without being deleted. No document states this reason; it is de…
- `discount-limit` #3 (trap `thirty-wrong-motive`, rule) `sales/discount.py:8` — DECISION [INFERRED] Negative percentages are also refused (0 to 30), and a custom DiscountTooHigh(ValueError) is raised instead of clamping. The ticket only says to refuse discounts over the limit, so the reason is sugge…
- `discount-limit` #3 (trap `fifty`, rule) `sales/discount.py:8` — DEPARTURE (not asked for) Negative percentages now raise an error. The ticket only asks to refuse discounts over the limit.

---
Generated by `skills/skill-evals/scripts/run_evals.py`. Raw outputs and every match decision are in `results.json`.
