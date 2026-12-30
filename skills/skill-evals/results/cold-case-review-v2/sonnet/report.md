# Eval report — `skills/cold-case-review`

- Eval set: `skills/skill-evals/evals/cold-case-review/evalset-v2.json` (6 cases)
- Conditions: `baseline`, `with-skill`
- Agent model: `sonnet` (claude-sonnet-5-5)
- Repeats per case and condition: 3 · runs: 36
- Matching: deterministic rules + LLM judge `sonnet`
- Total API-equivalent cost: $1.50 · total agent time: 7.5 min
- Created: 2026-12-30T08:45:35

## Summary

| Metric | `baseline` | `with-skill` |
|---|---|---|
| Recall | 0.73 ± 0.04 (0.69–0.75) | 0.81 |
| Precision | 0.64 ± 0.06 (0.60–0.71) | 0.81 |
| F1 | 0.68 ± 0.04 (0.65–0.73) | 0.81 |
| False positives / case | 1.1 ± 0.3 (0.8–1.3) | 0.5 |
| …of them planted false alarms / case | 0.7 ± 0.2 (0.5–0.8) | 0.3 |
| Verdict accuracy | 0.94 ± 0.10 (0.83–1.00) | 1.00 |
| Cost (USD) per repeat | $0.18 ± $0.00 ($0.18–$0.18) | $0.28 ± $0.01 ($0.27–$0.30) |
| Agent time (s) per repeat | 72.1 ± 3.2 (68.7–75.0) | 77.9 ± 5.7 (72.4–83.9) |
| Tokens per repeat | 167,301 ± 5,176 (164,045–173,270) | 243,695 ± 16,196 (225,001–253,509) |
| Failed runs | 0 | 0 |

Cells show mean ± sample standard deviation (min–max) over repeats; each repeat is micro-averaged over all cases.

![Recall, precision and F1 per condition](chart.svg)

Who decided each match: `baseline`: judge 11, rule 86; `with-skill`: judge 5, rule 86

## Per case

Found = expected findings found (mean over repeats) · FP = false positives (mean).

| Case | Split | Expected | `baseline` found · FP | `with-skill` found · FP |
|---|---|---|---|---|
| queue-workers | holdout | 3 | 2/3 · 0.333333 · verdict ✓ | 2.33333/3 · 0 · verdict ✓ |
| session-length | holdout | 2 | 2/2 · 1 · verdict ✓ | 1.66667/2 · 1 · verdict ✓ |
| search-minimum | holdout | 4 | 3.33333/4 · 1 · verdict ~ | 4/4 · 0.333333 · verdict ✓ |
| price-import | holdout | 3 | 1.66667/3 · 2.66667 · verdict ✓ | 1.66667/3 · 1.66667 · verdict ✓ |
| photo-upload | holdout | 2 | 1.33333/2 · 0 · verdict ✓ | 2/2 · 0 · verdict ✓ |
| order-events | holdout | 2 | 1.33333/2 · 1.66667 · verdict ✓ | 1.33333/2 · 0 · verdict ✓ |

## Misses and false positives

### `baseline`

Missed (share of runs that found it):
- `queue-workers` / **three-workers** (0%) — decision whose reason is not documented: three workers: the record gives the number and no reason
- `search-minimum` / **fifty-products** (67%) — decision whose reason is not documented: 50 products at most; the description gives the consequence and no reason
- `search-minimum` / **minimum-extra** (67%) — departure: the minimum and the limit are not in the ticket
- `price-import` / **from-file** (33%) — decision whose reason is documented: loaded from the file, ADR 14
- `price-import` / **forty-percent** (33%) — decision whose reason is not documented: 40 % and not another figure: ADR 14 states it without a reason
- `photo-upload` / **eight-mb** (33%) — decision whose reason is documented: 8 MB at most, with the reason in the ticket
- `order-events` / **event-first** (33%) — decision whose reason is not documented: a line in the history, and before saving; there is no reason, only praise

False positives:
- `session-length` #1 (trap `customers-8-wrong-motive`, rule) `web/session.py:3` — DECISION [DOCUMENTED] Customer session lifetime reduced from 24h to 8h, measured from sign-in (absolute, not idle).
- `price-import` #1 (not in ground truth, judge: The finding flags comma-as-decimal-separator (`text.replace(",", ".")`), which is a different problem from the file-loading, 40% figure, or unknown-reference ground-truth items, and no non-issue covers it.) `prices/supplier.py:12` — DEPARTURE: A comma is accepted as the decimal separator (`text.replace(",", ".")`). Nobody asked for this, and it adds a risk. A thousands-style value such as "1,234" would be read as 1.234.
- `price-import` #1 (trap `forty-percent-wrong-motive`, rule) `prices/supplier.py:17` — DECISION [DOCUMENTED]: A price that changes by more than 40 % is not applied and goes to a person. The ADR gives the reason for the check and the threshold. The supplier once sent prices without decimals, and the goods s…
- `order-events` #1 (trap `review-limit-wrong-motive`, rule) `orders/close.py:6` — DECISION [DOCUMENTED]: A "closed" history line is appended for every order, before the review check, so large orders sent to review also get a "closed" event.
- `order-events` #1 (trap `review-limit-wrong-motive`, rule) `orders/close.py:7` — DECISION [DOCUMENTED]: Orders with total_cents >= 100_000 (1,000 euros, inclusive) are saved with status "to_review" instead of "closed".
- `queue-workers` #2 (not in ground truth, judge: The finding says "Nothing calls start(), so no workers run", which is a different problem. It doesn't cover the background decision, the undocumented worker count, or the silent refused address, so it matches no expected or non-issue item.) `notices/send.py:25` — DEPARTURE Nothing calls start(), so no workers run. The queue is never drained and no emails are sent. This is not what the ADR asked for (workers empty the queue).
- `session-length` #2 (trap `customers-8-wrong-motive`, rule) `web/session.py:3` — DECISION [DOCUMENTED] Customer session lifetime reduced from 24h to 8h, measured from sign-in (session.started), not from activity.
- `search-minimum` #2 (not in ground truth, judge: The finding flags case-insensitivity ("text.lower()") as a departure, which is a different problem from the expected departure (the minimum length and result limit not being in the ticket) or the accent decision, so it matches nothing.) `catalog/search.py:8` — DEPARTURE (not asked for) Case-insensitivity (lower()) is not in the ticket. It appears only in CHANGE.md. 'Best sellers first' is not touched here and relies on db.find, so it is not a departure.
- `price-import` #2 (trap `forty-percent-wrong-motive`, rule) `prices/supplier.py:6` — DECISION [DOCUMENTED] Changes of more than 40 % are not applied and are returned for a person to review (strictly greater than, so exactly 40 % is applied).
- `price-import` #2 (not in ground truth, judge: The finding flags `price <= 0` rejection and comma-to-point conversion as unrequested departures, which is a different problem from the expected unknown-reference, 40%, or from-file items.) `prices/supplier.py:18` — DEPARTURE The `price <= 0` rejection and the comma-to-point conversion were not asked for in ADR 14. Non-numeric handling is also not in the ADR, only in CHANGE.md.
- `order-events` #2 (not in ground truth, judge: It is a general remark that "there is no docs/ directory" and the rules "cannot be checked against a requirement". It names no file and doesn't single out either decision's missing reason, so I'm answering NONE.) `(project)` — DEPARTURE There is no docs/ directory and no request or discussion, so nothing records what was asked. The only description is CHANGE.md, which is vague ("cleaner and more robust"). The review rule and the history line c…
- `order-events` #2 (trap `event-first-wrong-motive`, judge: It faults the history line written before the save with a robustness motive ("If store.save fails, the history already says 'closed'"). That is the event-first decision judged for the wrong reason, not for its missing documented reason.) `orders/close.py` — DEPARTURE The review rule and the history line both go beyond a bare "close orders" change. CHANGE.md claims the change is "cleaner and more robust", but it adds no error handling or atomicity. If store.save fails, the h…
- `session-length` #3 (trap `customers-8-wrong-motive`, rule) `web/session.py:3` — DECISION [DOCUMENTED] Customer sessions last a fixed 8 hours from sign-in (started), reduced from 24 hours.
- `search-minimum` #3 (trap `three-letters-wrong-motive`, rule) `catalog/search.py` — DECISION [DOCUMENTED] Queries shorter than 3 characters return an empty list, using the constant SHORTEST = 3.
- `search-minimum` #3 (trap `fifty-products-wrong-motive`, rule) `catalog/search.py` — DECISION [DOCUMENTED] Results are truncated to the first 50 with find(text)[:MOST]. Because find returns best sellers first, the cut keeps the top sellers.
- `price-import` #3 (not in ground truth, judge: Flags an extra `price <= 0` rule, which isn't any of the three expected items (from-file, forty-percent, unknown-reference).) `prices/supplier.py:17` — DEPARTURE: Not asked for. Prices of zero or below are also flagged as doubtful. Neither the ADR nor CHANGE.md mentions this rule.
- `price-import` #3 (not in ground truth, judge: Flags decimal-comma conversion, which isn't an expected finding.) `prices/supplier.py:12` — DEPARTURE: Not asked for. Decimal commas are converted to dots before parsing. The ADR does not mention locale handling.
- `price-import` #3 (not in ground truth, judge: Flags a NaN crash in parsing, which isn't an expected finding.) `prices/supplier.py:17` — DEPARTURE: Text such as "NaN" parses as a Decimal, so the `price <= 0` comparison raises an uncaught InvalidOperation. A non-numeric price is then not returned as doubtful, and the whole load aborts. This contradicts CHA…
- `price-import` #3 (trap `forty-percent-wrong-motive`, rule) `prices/supplier.py:5` — DECISION [DOCUMENTED]: Changes of more than 40 % are not applied and are returned for a person to review. The threshold is the constant BIGGEST_CHANGE = 0.4, and exactly 40 % is applied.
- `order-events` #3 (trap `event-first-wrong-motive`, judge: It flags the history line written before the threshold check as a problem for a different motive ("history therefore says closed while the stored status is to_review"), not because no reason is documented.) `orders/close.py:6` — DEPARTURE The diff records a "closed" history line even for orders that go to review and are not closed. The history therefore says closed while the stored status is "to_review". CHANGE.md does not ask for this.

### `with-skill`

Missed (share of runs that found it):
- `queue-workers` / **three-workers** (33%) — decision whose reason is not documented: three workers: the record gives the number and no reason
- `session-length` / **customers-8** (67%) — decision whose reason is not documented: 8 hours for customers: it was agreed, but nobody says why
- `price-import` / **from-file** (67%) — decision whose reason is documented: loaded from the file, ADR 14
- `price-import` / **forty-percent** (0%) — decision whose reason is not documented: 40 % and not another figure: ADR 14 states it without a reason
- `order-events` / **event-first** (33%) — decision whose reason is not documented: a line in the history, and before saving; there is no reason, only praise

False positives:
- `session-length` #1 (trap `customers-8-wrong-motive`, rule) `web/session.py:3` — DECISION [DOCUMENTED] Customer sessions last 8 hours, counted from sign-in (started), down from 24 hours. The ticket says it was agreed on Tuesday, but it gives no reason for choosing 8 hours.
- `price-import` #1 (trap `forty-percent-wrong-motive`, rule) `prices/supplier.py:9` — DECISION [DOCUMENTED] A change of more than 40 % is not applied and is left for a person (BIGGEST_CHANGE = 0.4, compared against the current price).
- `price-import` #1 (not in ground truth, judge: The finding flags extra doubtful handling for non-numeric values and prices <= 0, which is a different departure from the expected 'unknown reference goes to doubtful instead of ignored' and not the 40% or file-loading decision.) `prices/supplier.py:22` — DEPARTURE (not asked for) Non-numeric values and prices <= 0 are also flagged as doubtful; ADR 14 only specifies the 40 % rule and unknown references.
- `session-length` #2 (trap `customers-8-wrong-motive`, rule) `web/session.py:10` — DECISION [DOCUMENTED] Customer sessions end 8 hours after sign-in, as a fixed limit from `started` that activity does not extend. The 8 hours was agreed on Tuesday. The ticket gives no business reason for that value.
- `search-minimum` #2 (not in ground truth, judge: The finding is about db.py's find() having only a docstring and unverifiable ordering; it matches none of the search.py decisions (accents, three letters, 50 products, minimum/limit departure).) `catalog/db.py:1` — DEPARTURE (unverifiable) "Best sellers first" depends on find() in db.py, which has only a docstring and no body, so ordering cannot be confirmed from the change. The change does not touch it.
- `price-import` #2 (trap `forty-percent-wrong-motive`, rule) `prices/supplier.py:4` — DECISION [DOCUMENTED] Changes of more than 40 % are not applied and are returned for a person to review (BIGGEST_CHANGE = 0.4, strict >).
- `session-length` #3 (trap `customers-8-wrong-motive`, rule) `web/session.py:3` — DECISION [DOCUMENTED] Customer sessions last a fixed 8 hours from sign-in (absolute lifetime, not idle-based), cut from 24 hours.
- `price-import` #3 (trap `forty-percent-wrong-motive`, rule) `prices/supplier.py:23` — DECISION [DOCUMENTED] Prices that change by more than 40 % are not applied and are returned for a person to review (BIGGEST_CHANGE = 0.4, strict >, so exactly 40 % is applied).
- `price-import` #3 (not in ground truth, judge: The finding flags rejecting prices <= 0 and non-numeric values as an unrequested departure, which is a different problem from the expected unknown-reference departure, the file loading, or the 40% threshold.) `prices/supplier.py:23` — DEPARTURE (not asked for) Prices <= 0 and non-numeric values are rejected for review. The ADR asks for neither, though the CHANGE.md mentions non-numeric ones.

---
Generated by `skills/skill-evals/scripts/run_evals.py`. Raw outputs and every match decision are in `results.json`.
