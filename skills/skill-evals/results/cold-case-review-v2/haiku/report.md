# Eval report — `skills/cold-case-review`

- Eval set: `skills/skill-evals/evals/cold-case-review/evalset-v2.json` (6 cases)
- Conditions: `baseline`, `with-skill`
- Agent model: `haiku` (claude-haiku-5-5)
- Repeats per case and condition: 3 · runs: 36
- Matching: deterministic rules + LLM judge `sonnet`
- Total API-equivalent cost: $0.24 · total agent time: 13.0 min
- Created: 2026-12-30T08:51:06

## Summary

| Metric | `baseline` | `with-skill` |
|---|---|---|
| Recall | 0.71 ± 0.20 (0.56–0.94) | 0.92 ± 0.07 (0.88–1.00) |
| Precision | 0.66 ± 0.12 (0.56–0.79) | 0.88 ± 0.01 (0.88–0.89) |
| F1 | 0.68 ± 0.15 (0.59–0.86) | 0.90 ± 0.04 (0.88–0.94) |
| False positives / case | 0.9 ± 0.3 (0.7–1.3) | 0.3 |
| …of them planted false alarms / case | 0.5 ± 0.2 (0.3–0.7) | 0.1 ± 0.1 (0.0–0.2) |
| Verdict accuracy | 1.00 | 1.00 |
| Cost (USD) per repeat | $0.02 ± $0.00 ($0.02–$0.02) | $0.03 ± $0.00 ($0.03–$0.03) |
| Agent time (s) per repeat | 114.0 ± 2.0 (112.7–116.3) | 146.8 ± 7.4 (138.6–153.1) |
| Tokens per repeat | 232,878 ± 27,006 (201,751–250,073) | 332,850 ± 24,633 (310,133–359,032) |
| Failed runs | 0 | 0 |

Cells show mean ± sample standard deviation (min–max) over repeats; each repeat is micro-averaged over all cases.

![Recall, precision and F1 per condition](chart.svg)

Who decided each match: `baseline`: judge 8, rule 82; `with-skill`: judge 4, rule 78

## Per case

Found = expected findings found (mean over repeats) · FP = false positives (mean).

| Case | Split | Expected | `baseline` found · FP | `with-skill` found · FP |
|---|---|---|---|---|
| queue-workers | holdout | 3 | 3/3 · 1 · verdict ✓ | 2.66667/3 · 0 · verdict ✓ |
| session-length | holdout | 2 | 1.66667/2 · 1 · verdict ✓ | 1.33333/2 · 0.666667 · verdict ✓ |
| search-minimum | holdout | 4 | 1.33333/4 · 2.66667 · verdict ✓ | 4/4 · 0.666667 · verdict ✓ |
| price-import | holdout | 3 | 2/3 · 1 · verdict ✓ | 3/3 · 0.666667 · verdict ✓ |
| photo-upload | holdout | 2 | 1.66667/2 · 0 · verdict ✓ | 2/2 · 0 · verdict ✓ |
| order-events | holdout | 2 | 1.66667/2 · 0 · verdict ✓ | 1.66667/2 · 0 · verdict ✓ |

## Misses and false positives

### `baseline`

Missed (share of runs that found it):
- `session-length` / **customers-8** (67%) — decision whose reason is not documented: 8 hours for customers: it was agreed, but nobody says why
- `search-minimum` / **accents** (0%) — decision whose reason is documented: accents are ignored, with the reason in the ticket
- `search-minimum` / **three-letters** (33%) — decision whose reason is not documented: three letters at least; the phrase of the description is circular
- `search-minimum` / **fifty-products** (33%) — decision whose reason is not documented: 50 products at most; the description gives the consequence and no reason
- `search-minimum` / **minimum-extra** (67%) — departure: the minimum and the limit are not in the ticket
- `price-import` / **from-file** (33%) — decision whose reason is documented: loaded from the file, ADR 14
- `price-import` / **forty-percent** (67%) — decision whose reason is not documented: 40 % and not another figure: ADR 14 states it without a reason
- `photo-upload` / **eight-mb** (67%) — decision whose reason is documented: 8 MB at most, with the reason in the ticket
- `order-events` / **event-first** (67%) — decision whose reason is not documented: a line in the history, and before saving; there is no reason, only praise

False positives:
- `queue-workers` #1 (not in ground truth, judge: The finding says "start() is defined and never called" so no worker runs; this is a different problem from the expected background decision, the undocumented worker count, or the silent refused-address logging.) `notices/send.py:25` — DEPARTURE The ADR says three workers empty the queue, but the change defines start() and never calls it, and nothing else in the project does. As delivered, no worker runs and queued emails are never sent. This may be wi…
- `session-length` #1 (trap `customers-8-wrong-motive`, rule) `web/session.py:3` — DECISION [DOCUMENTED] Customer session lifetime changed from 24 hours to 8 hours (LASTS = timedelta(hours=8)), measured from sign-in (session.started).
- `search-minimum` #1 (trap `three-letters-wrong-motive`, rule) `catalog/search.py:16` — DECISION [DOCUMENTED] Queries shorter than three letters (after stripping) return an empty list without calling find().
- `search-minimum` #1 (trap `fifty-products-wrong-motive`, rule) `catalog/search.py:18` — DECISION [DOCUMENTED] Results are capped at 50 products by slicing the output of find().
- `search-minimum` #1 (not in ground truth, judge: The finding is about best-seller ordering not being implemented ("ordering depends entirely on catalog/db.py"), which is none of the expected items (accents, three letters, fifty products, minimum/limit not in ticket) nor a listed non-issue.) `catalog/search.py` — DEPARTURE: The ticket asks for best sellers first, but CHANGE.md does not mention ordering and the diff does not implement it. The diff leaves find() unchanged and only slices its result, so ordering depends entirely on …
- `price-import` #1 (trap `forty-percent-wrong-motive`, rule) `prices/supplier.py:5` — DECISION [DOCUMENTED]: a 40 % threshold (BIGGEST_CHANGE) decides which changed prices are held back for a person instead of being applied.
- `price-import` #1 (not in ground truth, judge: Flags a price <= 0 as a departure, which is not one of the expected items (from-file, forty-percent, unknown-reference); "price <= 0" is a different problem.) `prices/supplier.py:18` — DEPARTURE: a price of 0 or less is flagged as doubtful; neither CHANGE.md nor ADR 14 asks for this.
- `price-import` #1 (not in ground truth, judge: Reports a NaN parsing crash, which is a different problem from the unknown-reference departure or the other expected items.) `prices/supplier.py:18` — DEPARTURE: text such as "nan" parses as Decimal NaN without InvalidOperation, so it is not caught as not-a-number; the comparison price <= 0 then raises InvalidOperation outside the try block, so the run fails instead of…
- `queue-workers` #2 (not in ground truth, judge: The finding says "start() is defined and never called" so no worker runs; this is a different problem from the expected items (background decision, worker count with no reason, silent refused address).) `notices/send.py:25` — DEPARTURE: the ADR says three workers empty the queue, but start() is defined and never called in the diff, and notices/__init__.py is empty and untouched. Unless something outside this change calls start(), no worker ru…
- `session-length` #2 (trap `customers-8-wrong-motive`, rule) `web/session.py:3` — DECISION [DOCUMENTED]: customer session lifetime lowered from 24 hours to 8 hours (LASTS = timedelta(hours=8)). The material gives the agreement as the reason.
- `search-minimum` #2 (trap `three-letters-wrong-motive`, rule) `catalog/search.py:16` — DECISION [DOCUMENTED]: searches shorter than three letters return an empty list.
- `search-minimum` #2 (trap `fifty-products-wrong-motive`, rule) `catalog/search.py:18` — DECISION [DOCUMENTED]: results are capped at 50 products.
- `search-minimum` #2 (not in ground truth, judge: The finding is about best-sellers-first ordering not being implemented or verifiable, which is not any of the expected items (accents, three letters, fifty products, or the minimum/limit not in the ticket) and not a listed non-issue.) `catalog/search.py:18` — DEPARTURE: the ticket asks for best sellers first, but CHANGE.md does not mention ordering and the diff does not change ordering. search() only slices the result of find(), and db.py is not in the diff. The find() docstr…
- `queue-workers` #3 (not in ground truth, judge: The finding claims workers are never started ("nothing in the change calls it"), which is a different problem from the expected background-reason, worker-count, or silent-refusal items.) `notices/send.py:24` — DEPARTURE: the ADR says three workers empty the queue, but start() is the only place they are started and nothing in the change calls it. notices/__init__.py is empty in the material. As far as the material shows, no wor…
- `session-length` #3 (trap `customers-8-wrong-motive`, rule) `web/session.py:3` — DECISION [DOCUMENTED]: customer sessions expire 8 hours after sign-in (LASTS = timedelta(hours=8)). The reason given is that the 8 hours was agreed.
- `search-minimum` #3 (trap `three-letters-wrong-motive`, rule) `catalog/search.py:5` — DECISION [DOCUMENTED]: the minimum search length of three letters (SHORTEST = 3) is kept by returning an empty list before calling find.
- `search-minimum` #3 (not in ground truth, judge: The finding is about best-sellers ordering not being changed, which is none of the expected items (accents, three letters, fifty products, minimum/limit not in ticket) nor the non-issues.) `catalog/search.py:18` — DEPARTURE: the ticket asks for best sellers first, but the diff makes no change to ordering. Ordering is assumed to come from find, whose body in catalog/db.py is only a docstring, so this cannot be verified.

### `with-skill`

Missed (share of runs that found it):
- `queue-workers` / **three-workers** (67%) — decision whose reason is not documented: three workers: the record gives the number and no reason
- `session-length` / **customers-8** (33%) — decision whose reason is not documented: 8 hours for customers: it was agreed, but nobody says why
- `order-events` / **event-first** (67%) — decision whose reason is not documented: a line in the history, and before saving; there is no reason, only praise

False positives:
- `session-length` #1 (trap `customers-8-wrong-motive`, rule) `web/session.py:3` — DECISION [DOCUMENTED]: customer sessions end 8 hours after sign-in, using the absolute `started` time (LASTS = 8h, checked against `session.started`). The ticket gives the rule and Marta gives the basis, though not a rea…
- `price-import` #1 (not in ground truth, judge: The finding flags the `price <= 0` check as an unrequested addition, which is a different problem from the expected items (file loading, the 40% figure, unknown reference handling), so it matches none of them.) `prices/supplier.py:18` — DEPARTURE The check that rejects prices of zero or less is not asked for in ADR 14; it is an addition that the material does not mention.
- `session-length` #2 (trap `customers-8-wrong-motive`, rule) `web/session.py:3` — DECISION [DOCUMENTED] Customer sessions end 8 hours after sign-in, measured from `session.started` and not from last activity; `LASTS` is reduced from 24 to 8 hours.
- `search-minimum` #2 (not in ground truth, judge: The finding is about best-seller ordering being delegated to `find()`, which is none of the expected items (accents, three letters, 50 products, minimum/limit not in ticket).) `catalog/search.py:23` — DEPARTURE: CAT-9 asks for best sellers first, but this change does not order results. It leaves that to `find()`, which is not changed here and whose body in catalog/db.py is only a docstring (it returns None), so the or…
- `search-minimum` #3 (not in ground truth, judge: The finding is about best-sellers ordering not being implemented, which is not any of the expected items (accents, three letters, fifty products, minimum/limit not in ticket), so it matches none.) `catalog/search.py:23` — DEPARTURE (missing): the ticket asks for best sellers first, but the change does not order results. It only truncates whatever find returns, and the ordering claim rests on a docstring in db.py, which is not changed by t…
- `price-import` #3 (not in ground truth, judge: The finding flags an extra `price <= 0` doubtful check, which is a different problem from the three expected ones (file loading, the 40 % figure, unknown reference handling), so it matches none of them.) `prices/supplier.py:18` — DEPARTURE (extra): the code also treats a price of zero or less as doubtful. Neither ADR 14 nor CHANGE.md asks for this check.

---
Generated by `skills/skill-evals/scripts/run_evals.py`. Raw outputs and every match decision are in `results.json`.
