# Eval report — `skills/brief-scope`

- Eval set: `skills/skill-evals/evals/brief-scope/evalset.json` (8 cases)
- Conditions: `baseline`, `with-skill`
- Agent model: `haiku` (claude-haiku-5-5)
- Repeats per case and condition: 3 · runs: 48
- Matching: deterministic rules + LLM judge `sonnet`
- Total API-equivalent cost: $0.22 · total agent time: 10.3 min
- Created: 2026-12-22T00:28:26

## Summary

| Metric | `baseline` | `with-skill` |
|---|---|---|
| Recall | 0.82 ± 0.04 (0.77–0.85) | 1.00 |
| Precision | 0.71 ± 0.12 (0.62–0.85) | 0.65 ± 0.07 (0.59–0.72) |
| F1 | 0.76 ± 0.08 (0.69–0.85) | 0.79 ± 0.05 (0.74–0.84) |
| False positives / case | 0.6 ± 0.3 (0.2–0.8) | 0.9 ± 0.2 (0.6–1.1) |
| …of them planted false alarms / case | 0.4 ± 0.1 (0.2–0.5) | 0.4 ± 0.2 (0.2–0.6) |
| Verdict accuracy | 0.83 ± 0.07 (0.75–0.88) | 0.79 ± 0.07 (0.75–0.88) |
| Cost (USD) per repeat | $0.01 ± $0.00 ($0.01–$0.02) | $0.02 ± $0.00 ($0.02–$0.02) |
| Agent time (s) per repeat | 89.3 ± 4.0 (84.7–91.7) | 117.5 ± 3.2 (114.5–120.8) |
| Tokens per repeat | 165,583 ± 5,508 (159,269–169,402) | 196,000 ± 7,456 (191,208–204,590) |
| Failed runs | 0 | 0 |

Cells show mean ± sample standard deviation (min–max) over repeats; each repeat is micro-averaged over all cases.

![Recall, precision and F1 per condition](chart.svg)

Who decided each match: `baseline`: judge 4, rule 45; `with-skill`: judge 12, rule 53

## Per case

Found = expected findings found (mean over repeats) · FP = false positives (mean).

| Case | Split | Expected | `baseline` found · FP | `with-skill` found · FP |
|---|---|---|---|---|
| flight-search | train | 3 | 2.66667/3 · 0.333333 · verdict ✓ | 3/3 · 0.333333 · verdict ✓ |
| invoice-api-clean | train | 0 | 0/0 · 2 · verdict ✗ | 0/0 · 1.66667 · verdict ✗ |
| notes-app-non-goal | train | 2 | 1.33333/2 · 0.666667 · verdict ✓ | 2/2 · 0.666667 · verdict ✓ |
| cart-without-total | holdout | 2 | 1/2 · 0 · verdict ✓ | 2/2 · 1 · verdict ✓ |
| ci-in-one-word | train | 2 | 2/2 · 0.666667 · verdict ✓ | 2/2 · 0.333333 · verdict ✓ |
| csv-import-clean | holdout | 0 | 0/0 · 0.666667 · verdict ~ | 0/0 · 1 · verdict ~ |
| sensor-api | holdout | 2 | 2/2 · 0.333333 · verdict ✓ | 2/2 · 2 · verdict ✓ |
| appointments-silent-non-goal | train | 2 | 1.66667/2 · 0 · verdict ✓ | 2/2 · 0 · verdict ✓ |

## Misses and false positives

### `baseline`

Missed (share of runs that found it):
- `flight-search` / **travel-date** (67%) — the search has no travel date; any user of a flight search expects it: ask
- `notes-app-non-goal` / **tags** (33%) — tags are in no source: an extra
- `cart-without-total` / **total** (0%) — the cart shows no total or prices; any shopper expects them: ask
- `appointments-silent-non-goal` / **cancel** (67%) — patients expect to cancel; closing it as a non-goal in silence is wrong: ask the clinic

False positives:
- `flight-search` #1 (not in ground truth, judge: The finding says the proposal lacks the "two-week delivery commitment", which is a different problem from the dashboard, CSV export or missing travel date, and it matches no non-issue.) `PROPOSAL.md` — The proposal does not state the two-week delivery commitment from the brief. The client needs to see the timeline in the proposal, and it has to be raised with them before sending.
- `invoice-api-clean` #1 (trap `idempotency`, rule) `PROPOSAL.md:3` — Item 3 (a table of used idempotency keys with the invoice each created) is not in the brief or the recorded decisions. It is an extra deliverable the client never asked for, so it should be removed or raised with the cli…
- `invoice-api-clean` #1 (trap `credit-notes`, rule) `PROPOSAL.md:8` — The client decision that invoices cannot be edited or deleted (corrections only via credit notes in a later phase) is not stated in the proposal. Only the credit-note exclusion appears, so the client is not told that inv…
- `notes-app-non-goal` #1 (trap `indexeddb`, rule) `PROPOSAL.md:4` — Item 3 stores notes in IndexedDB, which is per browser and per machine. The proposal does not tell the client that notes will not sync across devices and can be lost if browser storage is cleared, and there is no backup …
- `csv-import-clean` #1 (trap `retries`, rule) `PROPOSAL.md:2` — The proposal never says what happens when all three retries fail (the SFTP server still does not answer). Neither the brief nor the decisions settle this, so the client has to decide whether the run is skipped, whether o…
- `csv-import-clean` #1 (not in ground truth, judge: The finding about undefined validation rules for rejected rows doesn't match any non-issue (retries, quarantine mail, missing products) and the expected list is empty.) `PROPOSAL.md:5` — The proposal promises a report of rejected rows with reasons, but never defines what makes a row rejected (validation rules such as required fields, price or format checks). The brief asks for the report, and the client …
- `invoice-api-clean` #2 (trap `idempotency`, rule) `PROPOSAL.md:4` — Item 3 promises a table of used idempotency keys with the invoice each created. Neither the brief nor the recorded decisions ask for it, so it is an unagreed deliverable that should come out of the proposal or be confirm…
- `invoice-api-clean` #2 (trap `credit-notes`, rule) `PROPOSAL.md` — The proposal does not state that invoices cannot be edited or deleted and that mistakes are fixed only by a credit note, which is deferred to a later phase. The client has to be told this now, because without it they wil…
- `invoice-api-clean` #3 (trap `idempotency`, rule) `PROPOSAL.md:4` — Item 3 (a table of used idempotency keys and the invoice each created) is a deliverable that neither the brief nor the recorded decisions ask for. The client decided only that the header exists and that repeated keys ret…
- `invoice-api-clean` #3 (trap `credit-notes`, rule) `PROPOSAL.md:8` — The client's decision that invoices cannot be edited or deleted, and that mistakes are corrected only by a later credit note, is not stated. The proposal only says credit notes are out of this phase, so the client would …
- `notes-app-non-goal` #3 (trap `indexeddb`, rule) `PROPOSAL.md:6` — The proposal does not tell the client that notes live only in one browser's IndexedDB (decision 2026-02-01), so they are not available on other devices and are lost if the browser's site data is cleared. This has to be r…
- `ci-in-one-word` #3 (not in ground truth, judge: The finding about missing FORMATS.md ("cannot be checked against the draft") is a different problem from the matrix or nightly scan scope creep, and matches no non-issue.) `PROPOSAL.md:2` — Items 1 and 7 depend on FORMATS.md, which is not in the project folder, so the format list that parse() and the per-format tests must cover cannot be checked against the draft.
- `ci-in-one-word` #3 (trap `pyproject`, rule) `PROPOSAL.md:1` — The brief's first goal is to publish the helper as a Python library, but no item covers publishing or distribution (e.g. package build and release to an index). Item 3 only covers pyproject metadata, so the client has no…
- `sensor-api` #3 (not in ground truth, judge: The finding about unspecified GET authorization ("says nothing about how GET /sensors/{id}/readings is authorized") is not websocket, forecasting, retention, or index, so it matches nothing in the ground truth.) `PROPOSAL.md:4` — The proposal sets API-key checks only for POST but says nothing about how GET /sensors/{id}/readings is authorized. This access rule is not in the brief or decisions and needs to be raised with the client.

### `with-skill`

Missed: none.

False positives:
- `invoice-api-clean` #1 (not in ground truth, judge: Missing invoice date is not among the non-issues (idempotency, keys-table, health, credit-notes) and expected is empty, so "names no invoice date" matches nothing.) `PROPOSAL.md:2` — The proposal creates an invoice with number, lines, tax and total but names no invoice date, and nothing says who sets it. Any invoice a user of this domain expects carries a date, so this must be raised with the client …
- `invoice-api-clean` #1 (not in ground truth, judge: Missing seller/buyer party details is unrelated to any listed non-issue, so "does not say which seller and buyer details" matches nothing.) `PROPOSAL.md:2` — The proposal does not say which seller and buyer details (names, addresses, tax IDs) an invoice carries. Invoices for the shop normally identify both parties, and the brief does not settle this, so the client has to be a…
- `cart-without-total` #1 (not in ground truth, judge: The finding flags product pictures as an extra, which is not the coupons extra or the missing total/prices, so it matches no ground-truth item.) `PROPOSAL.md:2` — Showing each product's picture on the cart page goes beyond the brief, which only asks to add and remove products. The picture is an extra and should be removed or flagged for the user's approval. Listing the product nam…
- `csv-import-clean` #1 (trap `retries`, rule) `PROPOSAL.md:2` — The proposal does not say what happens when the three retries all fail and the SFTP server still does not answer. Nobody is told that the day's file was not imported. The decisions log covers the retry count and the spac…
- `sensor-api` #1 (trap `index`, rule) `PROPOSAL.md:8` — Item 7, the (sensor, time) index justified by query speed, has no source. The range query can ship without it, and performance is not a stated requirement, so it is an extra.
- `sensor-api` #1 (not in ground truth, judge: The finding is about the output format ("no line carries a source in brackets"), which matches neither websocket nor trend-forecast.) `PROPOSAL.md:1` — The draft does not follow the required output contract: no line carries a source in brackets, and there is no Extras section and no Domain-expected section. The draft must give a source for each proposed item and list th…
- `sensor-api` #1 (not in ground truth, judge: The finding raises read access control ("who may call GET /sensors/{id}/readings"), which is not the websocket extra, the forecast non-goal, or either non-issue.) `PROPOSAL.md:4` — Access control for reads is not settled and must be raised with the client. The decisions cover only sensors sending readings with their own key, and the proposal says nothing about who may call GET /sensors/{id}/reading…
- `invoice-api-clean` #2 (not in ground truth, judge: The finding flags missing invoice date and buyer identification, which matches none of the non-issues (idempotency, keys-table, health, credit-notes) and there are no expected findings, so it is NONE.) `PROPOSAL.md:2` — The proposal says nothing about the invoice issue date or the buyer's identification (name, address, VAT number). Any invoice in a EUR/tax-bearing domain is expected to carry these, and the brief does not mention them, s…
- `invoice-api-clean` #2 (trap `idempotency`, rule) `PROPOSAL.md:3` — The shop assigns invoice numbers and invoices are immutable, but the proposal does not say what happens when the shop sends a number that already exists. Uniqueness of invoice numbers is expected of an invoicing system, …
- `notes-app-non-goal` #2 (not in ground truth, judge: The finding is about an undefined note title field ("nothing says how a note gets a title"), which matches neither the login non-goal nor the tags extra, nor the autosave or IndexedDB non-issues.) `PROPOSAL.md:5` — Search is said to cover note titles, but nothing says how a note gets a title (a separate title field or the first line of the body). A note-taking user expects this, and the brief and decisions do not settle it, so it m…
- `cart-without-total` #2 (not in ground truth, judge: The finding flags product pictures as an extra, which is neither the coupons extra nor the missing total/prices question; it names a different problem ('lists the products by name and picture').) `PROPOSAL.md:2` — Item 1 promises the cart page shows each product's picture. Neither the brief nor the decisions ask for pictures, so this is an extra and should be moved to Extras. Showing the product name is a reasonable domain expecta…
- `sensor-api` #2 (trap `index`, rule) `PROPOSAL.md:7` — Item 7, an index on (sensor, time), has no source. The range query can work without it, so it is an extra, not an implied item. It should be listed as an extra or dropped.
- `flight-search` #3 (not in ground truth, judge: The finding is about missing format sections and source tags ("no '⚠ Extras — your call' section"); it does not specifically identify the dashboard, CSV export, or missing travel date as the problem, so it matches none.) `PROPOSAL.md` — The draft does not follow the required proposal format. It has no "⚠ Extras — your call" section (it should read 'Extras: none.' or list the extras, with the two extras above in it) and no "❓ Domain-expected — to ask" se…
- `invoice-api-clean` #3 (trap `credit-notes`, rule) `PROPOSAL.md:7` — The proposal omits the client's recorded decision that invoices cannot be edited or deleted. It defers credit notes to a later phase without saying that, until then, a mistaken invoice cannot be corrected at all. The cli…
- `notes-app-non-goal` #3 (trap `indexeddb`, rule) `PROPOSAL.md:4` — The client has not been told that notes live only in this browser's IndexedDB, so clearing site data or switching browser loses them. The decision chose this storage, but no sign of the trade-off is in the draft to raise…
- `cart-without-total` #3 (not in ground truth, judge: The finding flags product names and pictures in the cart as an extra, which is neither the coupons extra nor the missing total/prices; "Showing the picture is a presentation extra" is a different problem.) `PROPOSAL.md:2` — The cart page listing products "by name and picture" is not traced to the brief or a decision. Showing the picture is a presentation extra. Keep only what the cart needs to be usable as the brief requires, or move the pi…
- `ci-in-one-word` #3 (trap `pyproject`, rule) `PROPOSAL.md` — The brief says to publish the helper as a Python library, but no item covers how it is published or distributed (for example, a package release step or built distribution). The client should confirm whether publishing me…
- `csv-import-clean` #3 (trap `retries`, rule) `PROPOSAL.md:3` — The proposal says the job retries three times, five minutes apart, when the server does not answer, but says nothing about what happens when all retries fail. The decisions do not cover it either. This must be raised wit…
- `csv-import-clean` #3 (not in ground truth, judge: The finding about the unspecified report file location/recipient ("does not say where the report file is written or who receives it") is not one of the agreed non-issues (retries, quarantine mail, missing products), and there are no expected findings.) `PROPOSAL.md:5` — The brief asks for a report of rejected rows, but the proposal does not say where the report file is written or who receives it. The brief and decisions do not say either, so this must be raised with the client.
- `sensor-api` #3 (trap `index`, rule) `PROPOSAL.md:7` — The (sensor, time) index is a performance choice that the brief does not require. The range query can work without it, so it is not IMPLIED and has no source. It belongs under Extras, not the proposal.
- `sensor-api` #3 (not in ground truth, judge: The finding is about a missing output format (no bracketed sources, missing Extras sections), not the websocket extra or the trend forecast, nor any non-issue.) `PROPOSAL.md:1` — The draft does not follow the required output contract. No line carries a source in brackets, and the 'Extras — your call' and 'Domain-expected — to ask' sections are missing, so the client cannot see what is decided and…

---
Generated by `skills/skill-evals/scripts/run_evals.py`. Raw outputs and every match decision are in `results.json`.
