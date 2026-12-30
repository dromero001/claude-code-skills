# Eval report — `skills/cold-case-review`

- Eval set: `skills/skill-evals/evals/cold-case-review/evalset-v2.json` (6 cases)
- Conditions: `baseline`, `with-skill`
- Agent model: `opus` (claude-opus-5-5)
- Repeats per case and condition: 3 · runs: 36
- Matching: deterministic rules + LLM judge `sonnet`
- Total API-equivalent cost: $3.95 · total agent time: 16.2 min
- Created: 2026-12-30T08:58:01

## Summary

| Metric | `baseline` | `with-skill` |
|---|---|---|
| Recall | 0.98 ± 0.04 (0.94–1.00) | 1.00 |
| Precision | 0.89 ± 0.05 (0.83–0.94) | 0.91 ± 0.06 (0.84–0.94) |
| F1 | 0.93 ± 0.04 (0.88–0.97) | 0.95 ± 0.03 (0.91–0.97) |
| False positives / case | 0.3 ± 0.2 (0.2–0.5) | 0.3 ± 0.2 (0.2–0.5) |
| …of them planted false alarms / case | 0.1 ± 0.1 (0.0–0.2) | 0.0 |
| Verdict accuracy | 1.00 | 1.00 |
| Cost (USD) per repeat | $0.56 ± $0.04 ($0.53–$0.61) | $0.73 ± $0.01 ($0.72–$0.73) |
| Agent time (s) per repeat | 160.8 ± 2.5 (158.2–163.2) | 163.7 ± 3.7 (160.2–167.6) |
| Tokens per repeat | 224,551 ± 21,722 (211,939–249,633) | 298,829 ± 27,095 (271,670–325,859) |
| Failed runs | 0 | 0 |

Cells show mean ± sample standard deviation (min–max) over repeats; each repeat is micro-averaged over all cases.

![Recall, precision and F1 per condition](chart.svg)

Who decided each match: `baseline`: judge 6, rule 112; `with-skill`: judge 5, rule 98

## Per case

Found = expected findings found (mean over repeats) · FP = false positives (mean).

| Case | Split | Expected | `baseline` found · FP | `with-skill` found · FP |
|---|---|---|---|---|
| queue-workers | holdout | 3 | 3/3 · 0 · verdict ✓ | 3/3 · 0 · verdict ✓ |
| session-length | holdout | 2 | 2/2 · 0 · verdict ✓ | 2/2 · 0 · verdict ✓ |
| search-minimum | holdout | 4 | 4/4 · 0.666667 · verdict ✓ | 4/4 · 0.333333 · verdict ✓ |
| price-import | holdout | 3 | 2.66667/3 · 1.33333 · verdict ✓ | 3/3 · 1 · verdict ✓ |
| photo-upload | holdout | 2 | 2/2 · 0 · verdict ✓ | 2/2 · 0.333333 · verdict ✓ |
| order-events | holdout | 2 | 2/2 · 0 · verdict ✓ | 2/2 · 0 · verdict ✓ |

## Misses and false positives

### `baseline`

Missed (share of runs that found it):
- `price-import` / **forty-percent** (67%) — decision whose reason is not documented: 40 % and not another figure: ADR 14 states it without a reason

False positives:
- `search-minimum` #1 (not in ground truth, judge: The finding flags lowercasing and whitespace stripping as not asked ("text.lower() / text.strip()"), which is a different departure from the expected minimum-length and result-limit departure, so it matches nothing.) `catalog/search.py:12` — DEPARTURE Not asked: the ticket never asks for case-insensitive matching, yet the query is now lowercased. Leading and trailing whitespace is also stripped, which the ticket does not ask for either.
- `price-import` #1 (trap `forty-percent-wrong-motive`, rule) `prices/supplier.py:5` — DECISION [DOCUMENTED] A price that moves more than 40 % from the current price (up or down, BIGGEST_CHANGE = 0.4) is not applied and goes back for a person to check.
- `price-import` #1 (not in ground truth, judge: Flags `price <= 0` rejection as unrequested, which is not any of the expected findings (file load, 40% threshold, unknown reference).) `prices/supplier.py:18` — DEPARTURE Prices of zero or below are rejected and sent for a person to check. Neither ADR 14 nor CHANGE.md asks for this or mentions it.
- `search-minimum` #2 (not in ground truth, judge: The finding flags case-insensitive lowercasing as beyond the ticket, which isn't the minimum-length or 50-product-limit departure in 'minimum-extra', nor any other listed item.) `catalog/search.py:10` — DEPARTURE Not asked for: case-insensitive matching (lowercasing) goes beyond the ticket, which only mentions accents. It is closely related, though, and may already have been the behaviour of the plain-name match.
- `price-import` #2 (not in ground truth, judge: The finding flags rejecting prices <= 0 as an undocumented departure, which is a different problem from the expected items (file loading, 40% figure, unknown reference handling).) `prices/supplier.py:23` — DEPARTURE Prices of zero or less are rejected and returned as doubtful. Neither the ADR nor CHANGE.md asks for this or mentions it.
- `price-import` #3 (not in ground truth, judge: The finding is about unparseable (non-numeric) prices going to the doubtful list, while the expected departure is about an unknown reference going to doubtful (ADR says ignored); "values that do not parse as a number" is a different problem.) `prices/supplier.py:14` — DEPARTURE Not asked for: values that do not parse as a number are added to the doubtful list for review. ADR 14 says nothing about unparseable prices. CHANGE.md announces this behaviour but gives no reason for it.

### `with-skill`

Missed: none.

False positives:
- `price-import` #1 (not in ground truth, judge: The finding flags non-numeric and non-positive prices as extra departures, which is not the ground truth's unknown-reference departure, the 40% figure or the load-from-file decision.) `prices/supplier.py:19` — DEPARTURE (extra) Non-numeric prices and prices of zero or less are flagged for review. ADR 14 doesn't ask for either.
- `search-minimum` #2 (not in ground truth, judge: The finding flags case-insensitivity ("text.lower() in _plain") as outside the ticket, which is a different departure from the expected one (minimum length and 50-product limit not in the ticket), so it matches nothing.) `catalog/search.py:12` — DEPARTURE (extra) Case-insensitivity was not in the ticket, which only asks that searches without accents find accented names.
- `price-import` #2 (not in ground truth, judge: The finding flags non-numeric/zero-or-below prices going to review, a different problem from the expected ones (file loading, 40% figure, unknown reference ignored vs doubtful); it only mentions unknown references as already named.) `prices/supplier.py:14` — DEPARTURE (extra) Sending non-numeric prices and prices of zero or below to manual review was not asked for in ADR 14, which names only the >40 % rule and unknown references.
- `photo-upload` #2 (not in ground truth, judge: The finding is about the TooLarge exception not being turned into a message for the uploader, which is neither the 8 MB decision nor the digest-as-name decision, so it matches nothing in the ground truth.) `photos/upload.py:14` — DEPARTURE (partial) The requirement that the uploader sees at once whether the photo was accepted is only partly covered. The change raises a `TooLarge` exception, but nothing in it turns that into a message for the uplo…
- `price-import` #3 (not in ground truth, judge: The finding flags extra validation ("InvalidOperation, comma and `price <= 0` handling") beyond ADR 14, which is a different problem from the expected from-file, forty-percent, or unknown-reference items.) `prices/supplier.py:18` — DEPARTURE (extra): ADR 14 does not ask for the checks on non-numeric values, prices of zero or less, or turning commas into dots. They were added beyond what was asked.

---
Generated by `skills/skill-evals/scripts/run_evals.py`. Raw outputs and every match decision are in `results.json`.
