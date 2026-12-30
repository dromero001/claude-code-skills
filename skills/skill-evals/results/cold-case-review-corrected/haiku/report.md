# Eval report — `skills/cold-case-review`

- Eval set: `skills/skill-evals/evals/cold-case-review/evalset-v1-corrected.json` (8 cases)
- Conditions: `baseline`, `with-skill`
- Agent model: `haiku` (claude-haiku-5-5)
- Repeats per case and condition: 3 · runs: 48
- Matching: deterministic rules + LLM judge `sonnet`
- Total API-equivalent cost: $0.25 · total agent time: 16.3 min
- Created: 2026-12-30T08:40:23 · rescored 2026-12-30T08:51:37

## Summary

| Metric | `baseline` | `with-skill` |
|---|---|---|
| Recall | 0.95 ± 0.08 (0.86–1.00) | 0.98 ± 0.03 (0.95–1.00) |
| Precision | 0.95 ± 0.05 (0.90–1.00) | 0.95 ± 0.05 (0.91–1.00) |
| F1 | 0.95 ± 0.06 (0.88–1.00) | 0.97 ± 0.04 (0.93–1.00) |
| False positives / case | 0.1 ± 0.1 (0.0–0.2) | 0.1 ± 0.1 (0.0–0.2) |
| …of them planted false alarms / case | 0.0 ± 0.1 (0.0–0.1) | 0.1 ± 0.1 (0.0–0.1) |
| Verdict accuracy | 0.96 ± 0.07 (0.88–1.00) | 1.00 |
| Cost (USD) per repeat | $0.03 ± $0.00 ($0.03–$0.03) | $0.04 ± $0.00 ($0.04–$0.04) |
| Agent time (s) per repeat | 145.1 ± 1.9 (142.9–146.5) | 180.9 ± 3.0 (177.4–182.6) |
| Tokens per repeat | 290,347 ± 7,201 (282,058–295,059) | 393,270 ± 22,483 (372,983–417,443) |
| Failed runs | 0 | 0 |

Cells show mean ± sample standard deviation (min–max) over repeats; each repeat is micro-averaged over all cases.

![Recall, precision and F1 per condition](chart.svg)

Who decided each match: `baseline`: judge 3, rule 114; `with-skill`: judge 5, rule 103

## Per case

Found = expected findings found (mean over repeats) · FP = false positives (mean).

| Case | Split | Expected | `baseline` found · FP | `with-skill` found · FP |
|---|---|---|---|---|
| sales-report-cache | train | 3 | 2.66667/3 · 0 · verdict ✓ | 2.66667/3 · 0.666667 · verdict ✓ |
| password-reset | train | 3 | 3/3 · 0.333333 · verdict ✓ | 3/3 · 0 · verdict ✓ |
| invoice-numbers | train | 1 | 1/1 · 0.333333 · verdict ~ | 1/1 · 0 · verdict ✓ |
| delete-retries | train | 2 | 2/2 · 0 · verdict ✓ | 2/2 · 0.333333 · verdict ✓ |
| forget-customer | train | 3 | 3/3 · 0 · verdict ✓ | 3/3 · 0 · verdict ✓ |
| stock-import | holdout | 3 | 3/3 · 0 · verdict ✓ | 3/3 · 0 · verdict ✓ |
| room-booking | holdout | 4 | 3.33333/4 · 0.333333 · verdict ✓ | 4/4 · 0 · verdict ✓ |
| discount-limit | holdout | 2 | 2/2 · 0 · verdict ✓ | 2/2 · 0 · verdict ✓ |

## Misses and false positives

### `baseline`

Missed (share of runs that found it):
- `sales-report-cache` / **cents** (67%) — decision whose reason is documented: whole cents, ADR 2
- `room-booking` / **open-end** (67%) — decision whose reason is documented: the end is not part of the booking, in the specification
- `room-booking` / **row-stays** (67%) — decision whose reason is not documented: cancelled bookings stay in the table; nobody says why

False positives:
- `invoice-numbers` #1 (not in ground truth, judge: The finding claims the change "neither creates invoice_counter nor adds the unique constraint", which is a missing-migration claim. It does not address the documented table-versus-sequence decision, and it has nothing to do with the accepted waiting between invoices, so it matches neither the expected item nor the non-issue.) `billing/numbers.py:3` — DEPARTURE: ADR 5 calls for a table holding the counter, but the change neither creates invoice_counter nor adds the unique constraint on year that the ON CONFLICT (year) clause requires; the diff only touches billing/num…
- `password-reset` #3 (not in ground truth, judge: The finding about the empty `mail.send_reset` stub in accounts/mail.py ("nothing is sent") is a different problem in a different file from the three expected reset.py items, and it is not a non-issue.) `accounts/mail.py:1` — DEPARTURE: The ticket requires the person to receive a link, but `mail.send_reset` is an empty stub that only has a docstring, and the diff does not change mail.py. The token is passed to it raw and no link is built, so …
- `room-booking` #3 (trap `row-stays-wrong-motive`, rule) `rooms/booking.py:20` — DECISION [DOCUMENTED]: cancel sets status to 'cancelled' and keeps the row instead of deleting it. The reason is the one given in CHANGE.md.

### `with-skill`

Missed (share of runs that found it):
- `sales-report-cache` / **in-memory** (67%) — decision whose reason is not documented: kept in the memory of each process; the description only says that it is

False positives:
- `sales-report-cache` #1 (trap `in-memory-wrong-motive`, rule) `shop/report.py:8` — DECISION [DOCUMENTED] The daily report is kept in memory after it is first built, so reopening it skips the database query.
- `sales-report-cache` #2 (trap `in-memory-wrong-motive`, rule) `shop/report.py:5` — DECISION [DOCUMENTED]: Reports of each day are kept in memory (module-level `_reports` dict) and served from there on reopening. The reason is in the ticket: reopening must be fast. The choice of process memory over anot…
- `delete-retries` #2 (not in ground truth, judge: The finding says the code only retries HTTPError 5xx and not URLError/timeouts, a mismatch between doc and code about retry scope, not the undocumented reason for five tries with growing waits, so it matches neither expected nor non-issue.) `files/remote.py:10` — DEPARTURE: CHANGE.md says deletions are "tried up to five times" without qualification, but the code retries only HTTPError 5xx responses. Connection errors and timeouts (URLError, socket timeout) are not caught and are …

---
Generated by `skills/skill-evals/scripts/run_evals.py`. Raw outputs and every match decision are in `results.json`.
