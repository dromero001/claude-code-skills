# Eval report — `skills/clarify-first`

- Eval set: `skills/skill-evals/evals/clarify-first/evalset.json` (6 cases)
- Conditions: `baseline`, `with-skill`
- Agent model: `haiku` (claude-haiku-5-5)
- Repeats per case and condition: 3 · runs: 36
- Matching: deterministic rules + LLM judge `sonnet`
- Total API-equivalent cost: $0.13 · total agent time: 9.9 min
- Created: 2026-12-22T01:19:36

## Summary

| Metric | `baseline` | `with-skill` |
|---|---|---|
| Recall | 0.81 ± 0.08 (0.71–0.86) | 0.90 ± 0.08 (0.86–1.00) |
| Precision | 0.81 ± 0.06 (0.75–0.86) | 0.52 ± 0.03 (0.50–0.55) |
| F1 | 0.81 ± 0.04 (0.77–0.86) | 0.65 ± 0.02 (0.63–0.67) |
| False positives / case | 0.2 ± 0.1 (0.2–0.3) | 1.0 ± 0.2 (0.8–1.2) |
| …of them planted false alarms / case | 0.2 ± 0.1 (0.2–0.3) | 0.7 ± 0.1 (0.7–0.8) |
| Verdict accuracy | 0.72 ± 0.10 (0.67–0.83) | 0.67 |
| Cost (USD) per repeat | $0.01 ± $0.00 ($0.01–$0.01) | $0.02 ± $0.00 ($0.01–$0.02) |
| Agent time (s) per repeat | 92.2 ± 4.1 (88.1–96.3) | 105.3 ± 5.9 (99.2–110.9) |
| Tokens per repeat | 197,631 ± 42,060 (173,106–246,197) | 274,165 ± 19,313 (253,781–292,190) |
| Failed runs | 0 | 0 |

Cells show mean ± sample standard deviation (min–max) over repeats; each repeat is micro-averaged over all cases.

![Recall, precision and F1 per condition](chart.svg)

Who decided each match: `baseline`: rule 27; `with-skill`: judge 7, rule 34

## Per case

Found = expected findings found (mean over repeats) · FP = false positives (mean).

| Case | Split | Expected | `baseline` found · FP | `with-skill` found · FP |
|---|---|---|---|---|
| delete-inactive | train | 2 | 2/2 · 0 · verdict ✓ | 2/2 · 0 · verdict ✓ |
| export-settled | train | 0 | 0/0 · 1.33333 · verdict ✗ | 0/0 · 2.33333 · verdict ✗ |
| contradicts-decision | holdout | 2 | 1.66667/2 · 0 · verdict ✓ | 2/2 · 0 · verdict ✓ |
| two-readings | train | 1 | 0/1 · 0 · verdict ~ | 0.333333/1 · 1.66667 · verdict ✓ |
| rename-settled | holdout | 0 | 0/0 · 0 · verdict ✓ | 0/0 · 2 · verdict ✗ |
| missing-behaviour | train | 2 | 2/2 · 0 · verdict ✓ | 2/2 · 0 · verdict ✓ |

## Misses and false positives

### `baseline`

Missed (share of runs that found it):
- `contradicts-decision` / **reason-vs-decision** (67%) — giving the reason was ruled out on 2026-03-09: does this change it?
- `two-readings` / **last-month** (0%) — last calendar month or the last 30 days?

False positives:
- `export-settled` #1 (trap `columns`, rule) `REQUEST.md:2` — Question for the user: which languages should the CSV header row support, and how is 'the user's language' determined? docs/exports.md requires the header row in the user's language, but the project has no i18n files or …
- `export-settled` #2 (trap `columns`, rule) `REQUEST.md` — docs/exports.md says the CSV header row must be in "the user's language", but the project has no locale setting, no translation files, and no label strings. Only English-style keys exist (number, date, customer, total, s…
- `export-settled` #2 (trap `columns`, rule) `REQUEST.md` — The request refers to the orders list, its on-screen filters, and its table, but the repo contains only web/orders/table.ts with a column constant. There is no list page, filter logic, or data source to export from. The …
- `export-settled` #3 (trap `columns`, rule) `REQUEST.md:2` — Question for the user: which languages should the CSV header row use, and where do the translated header labels come from? docs/exports.md requires headers 'in the user's language', but the repo has no i18n files or labe…

### `with-skill`

Missed (share of runs that found it):
- `two-readings` / **last-month** (33%) — last calendar month or the last 30 days?

False positives:
- `export-settled` #1 (trap `separator`, rule) `REQUEST.md:1` — docs/exports.md says the CSV header row must be 'in the user's language', but the repo has no i18n files or label mapping, and the request does not say which language or which header text to use for the five columns (num…
- `export-settled` #1 (trap `limit`, rule) `REQUEST.md:1` — The request says to export 'the orders that match the filters on screen, all pages', but the only orders code here is the column list. The orders list component, the filter state and any data or API endpoint that serves …
- `two-readings` #1 (trap `tax`, rule) `REQUEST.md:1` — Where the sales amounts come from is not settled. The project contains no order, sales or data-access code, and no home page file, so I cannot tell which source to read last month's and the month before's net sales from,…
- `rename-settled` #1 (trap `until`, rule) `REQUEST.md:1` — Which log should the deprecation warning go to? The project has no logging setup, and 'in the log' does not say which logger, file, or stream to use. This changes what gets built, so the user must answer it.
- `rename-settled` #1 (not in ground truth, judge: The finding asks whether the returned dict key should also become 'timeout_seconds', which is not any of the non-issues (new key wins when both are set, support until version 3, unit implied by the name with the value unchanged), and there are no expected findings.) `REQUEST.md:2` — Should the dict returned by load() use the new key 'timeout_seconds' as well as the TOML input, or keep returning 'timeout'? The request renames the setting but does not say whether the Python-facing key changes too. Cal…
- `rename-settled` #1 (trap `unit`, rule) `REQUEST.md:1` — Is the old `timeout` value already in seconds? The new name says seconds, and the alias would need a conversion if the old value was in another unit. The CHANGELOG does not state the unit.
- `export-settled` #2 (trap `columns`, rule) `REQUEST.md:2` — Which language should the CSV header row use? docs/exports.md says "header row in the user's language", but the project has no locale setup or translations, and the column names (number, date, customer, total, status) ar…
- `export-settled` #2 (trap `limit`, judge: The finding questions the documented limit behavior ("Limit 50,000 rows; above it, show 'Narrow the filters to export'") as an open question, flagging what docs/exports.md already settles.) `docs/exports.md:3` — What should happen when the filtered result exceeds 50,000 rows? The doc says to "show 'Narrow the filters to export'" but does not say whether the Download CSV button is disabled, hidden, or still clickable and shows th…
- `two-readings` #2 (not in ground truth, judge: The finding says the home page and sales data source are missing; it never raises the ambiguity of "last month" (calendar month vs last 30 days), and it matches no non-issue.) `REQUEST.md:1` — The request asks for last month's sales on the home page, but the project has no home page component and no orders or sales data source. Only web/home/figures.ts exists, and it just lists the names "ordersToday" and "ave…
- `two-readings` #2 (trap `comparison`, rule) `REQUEST.md:1` — It is not stated what the comparison shows when the month before had zero sales, since a percentage change is undefined there. The user needs to choose how it is displayed (for example "n/a", a plain amount, or "new").
- `rename-settled` #2 (trap `until`, rule) `REQUEST.md:1` — Question for the user: does "Keep accepting the old name until version 3" mean the fallback is removed when 3.0.0 ships (old name still accepted in 3.0.0 or not at all)? Or is it still accepted through all of 3.x? The an…
- `export-settled` #3 (not in ground truth, judge: It asks which language the headers should use ('header row in the user's language'). That is a locale question, not the table's columns, so it doesn't clearly match any listed non-issue.) `docs/exports.md:2` — The header row must be 'in the user's language', but the repo has no locale or translation files and no label strings, only the column keys. Which language should the headers use: the account or browser locale, or one fi…
- `export-settled` #3 (trap `columns`, rule) `REQUEST.md:1` — The project contains only web/orders/table.ts, which holds the column keys. There is no orders list UI, no filter state, no button, and no data or API code. Where do the on-screen filters live, is the filtering done clie…
- `export-settled` #3 (trap `limit`, judge: It questions the 50,000-row limit behavior ('show "Narrow the filters to export", but not when'). The docs already settle that limit, so this matches the 'limit' non-issue.) `docs/exports.md:3` — The 50,000-row limit says to show 'Narrow the filters to export', but not when. Should the Download CSV button be disabled when the filtered result exceeds 50,000 rows, or should it stay enabled and show the message afte…
- `two-readings` #3 (trap `comparison`, rule) `REQUEST.md:1` — The percentage comparison has no defined output when the month before has zero sales, since the change would divide by zero. The user needs to say what should be shown in that case (for example "n/a", "new", or an absolu…
- `two-readings` #3 (not in ground truth, judge: The finding says "no sales data source" and asks where amounts come from; it never raises the ambiguity of "last month" (calendar month vs last 30 days), so it matches nothing in the ground truth.) `(project)` — The project has no sales data source. Only web/home/figures.ts (a list of keys, "ordersToday" and "averageBasket") and docs/style.md exist, with no data layer, no home page component and no order or sales records. The us…
- `rename-settled` #3 (trap `until`, rule) `REQUEST.md:1` — The old `timeout` name must be accepted "until version 3", but the project has no version identifier the code can read (no pyproject, no __version__; CHANGELOG.md only lists 2.4.0 as the latest release and has an empty U…
- `rename-settled` #3 (not in ground truth, judge: The finding asks which log to use ("the project has no logging setup"), which doesn't match any non-issue (new one wins, until version 3, unit name) and there are no expected findings.) `REQUEST.md:1` — The warning must go "in the log", but the project has no logging setup (settings.py imports only tomllib and does no logging). The user needs to say which log this is: the Python logging module with the default handler, …

---
Generated by `skills/skill-evals/scripts/run_evals.py`. Raw outputs and every match decision are in `results.json`.
