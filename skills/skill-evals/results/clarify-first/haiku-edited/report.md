# Eval report — `skills/clarify-first`

- Eval set: `skills/skill-evals/evals/clarify-first/evalset.json` (6 cases)
- Conditions: `with-skill`
- Agent model: `haiku` (claude-haiku-5-5)
- Repeats per case and condition: 3 · runs: 18
- Matching: deterministic rules + LLM judge `sonnet`
- Total API-equivalent cost: $0.07 · total agent time: 5.7 min
- Created: 2026-12-22T01:47:30

## Summary

| Metric | `with-skill` |
|---|---|
| Recall | 1.00 |
| Precision | 0.64 ± 0.06 (0.58–0.70) |
| F1 | 0.78 ± 0.04 (0.74–0.82) |
| False positives / case | 0.7 ± 0.2 (0.5–0.8) |
| …of them planted false alarms / case | 0.5 ± 0.2 (0.3–0.7) |
| Verdict accuracy | 0.67 |
| Cost (USD) per repeat | $0.02 ± $0.00 ($0.01–$0.02) |
| Agent time (s) per repeat | 113.1 ± 5.9 (106.5–118.1) |
| Tokens per repeat | 278,301 ± 28,225 (245,723–295,392) |
| Failed runs | 0 |

Cells show mean ± sample standard deviation (min–max) over repeats; each repeat is micro-averaged over all cases.

![Recall, precision and F1 per condition](chart.svg)

Who decided each match: `with-skill`: judge 4, rule 35

## Per case

Found = expected findings found (mean over repeats) · FP = false positives (mean).

| Case | Split | Expected | `with-skill` found · FP |
|---|---|---|---|
| delete-inactive | train | 2 | 2/2 · 0 · verdict ✓ |
| export-settled | train | 0 | 0/0 · 1.66667 · verdict ✗ |
| contradicts-decision | holdout | 2 | 2/2 · 0 · verdict ✓ |
| two-readings | train | 1 | 1/1 · 0.333333 · verdict ✓ |
| rename-settled | holdout | 0 | 0/0 · 2 · verdict ✗ |
| missing-behaviour | train | 2 | 2/2 · 0 · verdict ✓ |

## Misses and false positives

### `with-skill`

Missed: none.

False positives:
- `export-settled` #1 (trap `separator`, rule) `REQUEST.md` — Question for the user: in which language should the CSV header row be? docs/exports.md says 'header row in the user's language', but the repo has no locale or translation files and nothing defines which language applies,…
- `two-readings` #1 (trap `comparison`, rule) `REQUEST.md:1` — No rule for when the month before has zero sales, so the percentage change is undefined. The user needs to decide what the home page shows then (e.g. a dash, "new", or the absolute amount only). docs/style.md only specif…
- `rename-settled` #1 (not in ground truth, judge: Asks whether load()'s returned dict key should be renamed; none of the non-issues (new key wins, until version 3, unit unchanged) covers this, and there are no expected findings.) `REQUEST.md:1` — Should the dict returned by load() also use the new key `timeout_seconds`, or keep returning `timeout` so existing callers of load() keep working? The request only says to rename 'the setting', and the two readings give …
- `rename-settled` #1 (not in ground truth, judge: Asks which logger or destination the deprecation warning should use; this isn't covered by any non-issue.) `REQUEST.md:1` — Where should the deprecation warning go? 'A warning in the log' needs a specific logger or destination, and the project has no logging setup at all, so the warning's visible destination (stderr via Python's default handl…
- `export-settled` #2 (trap `limit`, rule) `REQUEST.md:2` — Question for the user: in which language should the CSV header row be, and where do the translated column labels come from? docs/exports.md requires the header row "in the user's language", but it does not say whether th…
- `rename-settled` #2 (trap `until`, rule) `REQUEST.md:1` — Question: does "Keep accepting the old name until version 3" mean the old name still works in version 3 and is dropped in 3.0.0 (so 2.x is the last to accept it), or does it stay accepted through version 3 and drop after…
- `rename-settled` #2 (trap `both`, rule) `REQUEST.md:2` — Question: when both keys are present, should the deprecation warning about the old name still be logged, or only the silent precedence rule applied? The request says the new one wins but says nothing about the warning in…
- `export-settled` #3 (trap `columns`, rule) `REQUEST.md:2` — Which header labels does the CSV use, and which language is 'the user's language'? docs/exports.md requires the header row in the user's language, but the repo has no translations or locale setting, and web/orders/table.…
- `export-settled` #3 (trap `columns`, rule) `REQUEST.md:2` — Should the status column export the raw status code or the human-readable label shown in the table? The table rendering is not in the repo, and the two options give visibly different cell values.
- `export-settled` #3 (trap `separator`, judge: The finding questions the number format ("amounts with a decimal comma" with no grouping rule), which falls under the separator choice that docs/exports.md already settles. The match is uncertain because the non-issue description gives no detail.) `docs/exports.md:2` — Amounts use a decimal comma, but the doc does not say whether thousands are grouped (e.g. 1.234,50 or 1234,50). The two readings give visibly different amounts.
- `rename-settled` #3 (trap `unit`, rule) `REQUEST.md:1` — Unit of the setting is unknown. Renaming `timeout` to `timeout_seconds` only keeps values the same if the old `timeout` was already in seconds. Nothing in the project says the unit, and if the old value was in millisecon…
- `rename-settled` #3 (not in ground truth, judge: The finding asks which log the warning should go to ("no logging setup and no log destination"), which doesn't match any non-issue ("the new one wins", "until version 3", or the unit-in-name point), and there are no expected findings.) `REQUEST.md:1` — The warning must go "in the log", but the project has no logging setup and no log destination. The user needs to say which log it means (Python logging module logger, stderr, or a specific log file), since that decides w…

---
Generated by `skills/skill-evals/scripts/run_evals.py`. Raw outputs and every match decision are in `results.json`.
