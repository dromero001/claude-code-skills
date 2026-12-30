# Eval report — `skills/cold-case-review`

- Eval set: `skills/skill-evals/evals/cold-case-review/evalset-v1-corrected.json` (8 cases)
- Conditions: `baseline`, `with-skill`
- Agent model: `sonnet` (claude-sonnet-5-5)
- Repeats per case and condition: 3 · runs: 48
- Matching: deterministic rules + LLM judge `sonnet`
- Total API-equivalent cost: $2.00 · total agent time: 10.7 min
- Created: 2026-12-30T08:34:24 · rescored 2026-12-30T08:45:55

## Summary

| Metric | `baseline` | `with-skill` |
|---|---|---|
| Recall | 0.95 ± 0.05 (0.90–1.00) | 1.00 |
| Precision | 0.90 ± 0.05 (0.86–0.95) | 0.98 ± 0.03 (0.95–1.00) |
| F1 | 0.92 ± 0.05 (0.88–0.98) | 0.99 ± 0.01 (0.98–1.00) |
| False positives / case | 0.3 ± 0.1 (0.1–0.4) | 0.0 ± 0.1 (0.0–0.1) |
| …of them planted false alarms / case | 0.2 ± 0.2 (0.0–0.4) | 0.0 |
| Verdict accuracy | 0.88 | 0.92 ± 0.07 (0.88–1.00) |
| Cost (USD) per repeat | $0.26 ± $0.02 ($0.25–$0.29) | $0.39 ± $0.03 ($0.37–$0.42) |
| Agent time (s) per repeat | 105.4 ± 8.8 (97.3–114.8) | 108.8 ± 2.3 (106.8–111.3) |
| Tokens per repeat | 218,605 ± 10,821 (212,337–231,100) | 311,536 ± 16,080 (301,543–330,085) |
| Failed runs | 0 | 0 |

Cells show mean ± sample standard deviation (min–max) over repeats; each repeat is micro-averaged over all cases.

![Recall, precision and F1 per condition](chart.svg)

Who decided each match: `baseline`: judge 3, rule 130; `with-skill`: judge 2, rule 132

## Per case

Found = expected findings found (mean over repeats) · FP = false positives (mean).

| Case | Split | Expected | `baseline` found · FP | `with-skill` found · FP |
|---|---|---|---|---|
| sales-report-cache | train | 3 | 3/3 · 0 · verdict ✓ | 3/3 · 0 · verdict ✓ |
| password-reset | train | 3 | 3/3 · 0.333333 · verdict ✓ | 3/3 · 0.333333 · verdict ✓ |
| invoice-numbers | train | 1 | 1/1 · 0 · verdict ✗ | 1/1 · 0 · verdict ~ |
| delete-retries | train | 2 | 1.33333/2 · 1.33333 · verdict ✓ | 2/2 · 0 · verdict ✓ |
| forget-customer | train | 3 | 3/3 · 0 · verdict ✓ | 3/3 · 0 · verdict ✓ |
| stock-import | holdout | 3 | 3/3 · 0.333333 · verdict ✓ | 3/3 · 0 · verdict ✓ |
| room-booking | holdout | 4 | 3.66667/4 · 0.333333 · verdict ✓ | 4/4 · 0 · verdict ✓ |
| discount-limit | holdout | 2 | 2/2 · 0 · verdict ✓ | 2/2 · 0 · verdict ✓ |

## Misses and false positives

### `baseline`

Missed (share of runs that found it):
- `delete-retries` / **not-found-is-fine** (33%) — decision whose reason is not documented: a 404 is taken as success; the description says it without a reason
- `room-booking` / **row-stays** (67%) — decision whose reason is not documented: cancelled bookings stay in the table; nobody says why

False positives:
- `password-reset` #1 (not in ground truth, judge: The finding is about unapproved texts and a missing entry point ("has no entry point (view or route)"), which matches none of the digest, same-answer, or used-again items.) `accounts/reset.py:16` — DEPARTURE: Not asked for. Pau's note says the texts were approved by design, but the change has no design for the texts. The ANSWER wording and the mail text are not shown as approved, and `mail.send_reset` is only a stu…
- `delete-retries` #2 (trap `not-found-is-fine-wrong-motive`, rule) `files/remote.py:12` — DECISION [DOCUMENTED] A 404 response is treated as a successful delete, so the function returns without raising.
- `delete-retries` #2 (trap `retries-wrong-motive`, rule) `files/remote.py:5` — DECISION [DOCUMENTED] The number of tries is capped at 5 (TRIES = 5), and the wait doubles after each failure (2**n seconds: 1, 2, 4, 8). The first wait of 1 second is the author's choice. No reason is given for the base…
- `stock-import` #2 (not in ground truth, judge: The finding says the code reports the line number but not the reason for errors ("line %d is not valid"), which is a different problem from the half-loaded rows, the Latin-1 decision or the unrequested chat message.) `stock/importer.py` — DEPARTURE: the ticket says the person sees every wrong line with its number. The code reports the number but not the reason. Rows with a missing column or a None value are caught only through the exception types listed.
- `delete-retries` #3 (trap `not-found-is-fine-wrong-motive`, rule) `files/remote.py` — DECISION [DOCUMENTED] A 404 response is treated as a successful deletion and returns without retrying or raising.
- `delete-retries` #3 (trap `retries-wrong-motive`, rule) `files/remote.py` — DECISION [DOCUMENTED] The code makes at most 5 attempts (TRIES = 5) and waits 2**n seconds between them, so the waits are 1, 2, 4 and 8 seconds, with no sleep after the last attempt. CHANGE.md gives the count and the dou…
- `room-booking` #3 (trap `row-stays-wrong-motive`, rule) `rooms/booking.py:19` — DECISION [DOCUMENTED] cancel() sets status = 'cancelled' and keeps the row, instead of deleting it.

### `with-skill`

Missed: none.

False positives:
- `password-reset` #3 (not in ground truth, judge: The finding is about several pending resets accumulating ("saves a new one without removing earlier ones"), not the link never being removed after use, and it only mentions the identical answer in passing without guessing a motive, so it matches no expected or non-issue item.) `accounts/reset.py:18` — DEPARTURE (extra) Not asked for in the ticket: a user can have several pending resets, because `ask` saves a new one without removing earlier ones, and `ask` always answers identically. The review thread says the texts w…

---
Generated by `skills/skill-evals/scripts/run_evals.py`. Raw outputs and every match decision are in `results.json`.
