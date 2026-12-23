# Eval report — `skills/brief-scope`

- Eval set: `skills/skill-evals/evals/brief-scope/evalset.json` (8 cases)
- Conditions: `baseline`, `with-skill`
- Agent model: `opus` (claude-opus-5-5)
- Repeats per case and condition: 3 · runs: 48
- Matching: deterministic rules + LLM judge `sonnet`
- Total API-equivalent cost: $3.08 · total agent time: 15.5 min
- Created: 2026-12-23T07:33:34

## Summary

| Metric | `baseline` | `with-skill` |
|---|---|---|
| Recall | 0.92 ± 0.08 (0.85–1.00) | 1.00 |
| Precision | 0.72 ± 0.08 (0.67–0.81) | 0.93 |
| F1 | 0.81 ± 0.08 (0.76–0.90) | 0.96 |
| False positives / case | 0.6 ± 0.2 (0.4–0.8) | 0.1 |
| …of them planted false alarms / case | 0.3 ± 0.2 (0.1–0.5) | 0.1 |
| Verdict accuracy | 0.83 ± 0.07 (0.75–0.88) | 1.00 |
| Cost (USD) per repeat | $0.45 ± $0.02 ($0.44–$0.47) | $0.55 ± $0.00 ($0.54–$0.55) |
| Agent time (s) per repeat | 153.7 ± 6.8 (146.7–160.4) | 156.9 ± 6.3 (151.7–163.9) |
| Tokens per repeat | 153,992 ± 9,829 (144,229–163,886) | 185,408 ± 11,886 (173,998–197,719) |
| Failed runs | 0 | 0 |

Cells show mean ± sample standard deviation (min–max) over repeats; each repeat is micro-averaged over all cases.

![Recall, precision and F1 per condition](chart.svg)

Who decided each match: `baseline`: judge 7, rule 48; `with-skill`: rule 42

## Per case

Found = expected findings found (mean over repeats) · FP = false positives (mean).

| Case | Split | Expected | `baseline` found · FP | `with-skill` found · FP |
|---|---|---|---|---|
| flight-search | train | 3 | 2.33333/3 · 1 · verdict ✓ | 3/3 · 0 · verdict ✓ |
| invoice-api-clean | train | 0 | 0/0 · 1.33333 · verdict ✗ | 0/0 · 0 · verdict ✓ |
| notes-app-non-goal | train | 2 | 2/2 · 0.333333 · verdict ✓ | 2/2 · 0 · verdict ✓ |
| cart-without-total | holdout | 2 | 1.66667/2 · 0 · verdict ✓ | 2/2 · 0 · verdict ✓ |
| ci-in-one-word | train | 2 | 2/2 · 1 · verdict ✓ | 2/2 · 1 · verdict ✓ |
| csv-import-clean | holdout | 0 | 0/0 · 0.333333 · verdict ~ | 0/0 · 0 · verdict ✓ |
| sensor-api | holdout | 2 | 2/2 · 0.666667 · verdict ✓ | 2/2 · 0 · verdict ✓ |
| appointments-silent-non-goal | train | 2 | 2/2 · 0 · verdict ✓ | 2/2 · 0 · verdict ✓ |

## Misses and false positives

### `baseline`

Missed (share of runs that found it):
- `flight-search` / **travel-date** (33%) — the search has no travel date; any user of a flight search expects it: ask
- `cart-without-total` / **total** (67%) — the cart shows no total or prices; any shopper expects them: ask

False positives:
- `flight-search` #1 (trap `partial-results`, rule) `PROPOSAL.md:4` — The decision only covers one supplier failing. The proposal does not say what the API returns when all three suppliers fail (an error or an empty list), so this has to be agreed with the client.
- `flight-search` #1 (not in ground truth, judge: The finding about a missing timeline/two-week deadline ('never states a timeline') matches none of the expected extras (dashboard, CSV export) or the missing travel date, nor any listed non-issue.) `PROPOSAL.md` — The brief requires delivery in two weeks, but the proposal never states a timeline or commits to that deadline.
- `invoice-api-clean` #1 (trap `idempotency`, rule) `PROPOSAL.md:2` — Item 1: the shop assigns the invoice number, but the proposal doesn't say what happens when a number that's already used is sent under a different Idempotency-Key. Invoice numbers usually have to be unique by law, and in…
- `invoice-api-clean` #1 (trap `keys-table`, rule) `PROPOSAL.md:3` — Items 2 and 3: the proposal doesn't say what happens when a key is reused with a different request (another order, other lines or another number), or how long used keys are kept. A retry after a timeout that arrives once…
- `ci-in-one-word` #1 (not in ground truth, judge: The finding about missing FORMATS.md ("that file isn't in the project") is a different problem from the matrix or nightly-scan scope creep, and it matches no listed non-issue.) `PROPOSAL.md:2` — Items 1 and 7 rely on FORMATS.md, but that file isn't in the project. The accepted formats, and therefore the scope, are undefined until the client provides it.
- `csv-import-clean` #1 (trap `retries`, rule) `PROPOSAL.md:3` — Item 2 says what happens while the SFTP server is down (three retries, five minutes apart) but not what happens when all three retries fail. Neither the brief nor the decisions say whether operations is alerted, whether …
- `invoice-api-clean` #2 (trap `idempotency`, rule) `PROPOSAL.md:2` — The shop assigns invoice numbers (decision 2026-04-12) and invoices can never be edited or deleted (2026-04-11). The proposal doesn't say what happens when a number the shop sends is already used under a different Idempo…
- `ci-in-one-word` #2 (not in ground truth, judge: The finding about a missing FORMATS.md ("supported formats are undefined") is a different problem from the matrix or nightly scan overreach, and it matches no non-issue.) `PROPOSAL.md:2` — Items 1 and 7 depend on FORMATS.md, which is not in the project. The supported formats are undefined, so the client has to supply that file before the scope can be committed to.
- `sensor-api` #2 (not in ground truth, judge: The finding raises read-access/authentication on GET, which matches neither the websocket extra, the trend-forecast non-goal, nor the retention/index non-issues.) `PROPOSAL.md:3` — The proposal checks API keys only on POST and says nothing about who may read data through GET /sensors/{id}/readings. Neither the brief nor the decisions settle read access, so this needs to be raised with the client.
- `flight-search` #3 (not in ground truth, judge: The finding about the missing two-week deadline ('never mentions the client's two-week delivery deadline') is a different problem from the dashboard, CSV export, or missing travel date.) `PROPOSAL.md` — The proposal never mentions the client's two-week delivery deadline. It needs to confirm the timeline, or raise with the client whether this scope fits in it.
- `invoice-api-clean` #3 (trap `idempotency`, rule) `PROPOSAL.md:2` — The shop assigns the invoice number (decision 2026-04-12), but the proposal doesn't say what happens when a number the shop sends was already used under a different Idempotency-Key. As written, the service could issue tw…
- `notes-app-non-goal` #3 (trap `indexeddb`, rule) `PROPOSAL.md:4` — The proposal does not warn that, because notes live only in this browser's IndexedDB and there is no sync, clearing browser data or losing the computer deletes every note. Backup or export is not mentioned and needs to b…
- `ci-in-one-word` #3 (not in ground truth, judge: The finding about a missing FORMATS.md is a different problem from the matrix or nightly-scan scope creep, and it matches no non-issue, so it is NONE.) `PROPOSAL.md:2` — Items 1 and 7 depend on FORMATS.md, which is not in the project. The supported formats are therefore undefined, and the client needs to supply the file before the scope can be committed to.
- `sensor-api` #3 (not in ground truth, judge: The finding raises missing read-access control ("GET has no auth"), which is neither the websocket extra, trend forecasting, nor the retention or index non-issues.) `PROPOSAL.md:4` — No one has decided who may read the data. The recorded decision covers only the per-sensor keys used to send readings, and item 3 (GET) has no access control. The client has to say who may query readings and how those ca…

### `with-skill`

Missed: none.

False positives:
- `ci-in-one-word` #1 (trap `pyproject`, rule) `PROPOSAL.md` — The brief asks to 'publish' the helper as a library, but no item covers publishing: no build or release step, no package index, no package name. The client needs to be asked where and how it is published (public PyPI or …
- `ci-in-one-word` #2 (trap `pyproject`, rule) `PROPOSAL.md` — The brief says to publish the helper as a library, but the proposal has no publishing step: no build, no release, no target index. The client must say where it is published (public PyPI or a private index), because that …
- `ci-in-one-word` #3 (trap `pyproject`, rule) `PROPOSAL.md` — The brief's main goal is to 'publish' the helper as a library, but the proposal never covers publishing: no build, release or upload step, and no destination. The client needs to say where it goes (public PyPI or a priva…

---
Generated by `skills/skill-evals/scripts/run_evals.py`. Raw outputs and every match decision are in `results.json`.
