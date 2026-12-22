# Eval report — `skills/brief-scope`

- Eval set: `skills/skill-evals/evals/brief-scope/evalset.json` (8 cases)
- Conditions: `with-skill`
- Agent model: `sonnet` (claude-sonnet-5-5)
- Repeats per case and condition: 3 · runs: 24
- Matching: deterministic rules + LLM judge `sonnet`
- Total API-equivalent cost: $0.90 · total agent time: 5.0 min
- Created: 2026-12-22T01:51:52

## Summary

| Metric | `with-skill` |
|---|---|
| Recall | 1.00 |
| Precision | 0.65 ± 0.11 (0.54–0.76) |
| F1 | 0.79 ± 0.08 (0.70–0.87) |
| False positives / case | 0.9 ± 0.4 (0.5–1.4) |
| …of them planted false alarms / case | 0.5 ± 0.1 (0.4–0.6) |
| Verdict accuracy | 0.75 |
| Cost (USD) per repeat | $0.28 ± $0.00 ($0.28–$0.28) |
| Agent time (s) per repeat | 100.2 ± 1.9 (98.4–102.2) |
| Tokens per repeat | 185,331 ± 456 (185,063–185,857) |
| Failed runs | 0 |

Cells show mean ± sample standard deviation (min–max) over repeats; each repeat is micro-averaged over all cases.

![Recall, precision and F1 per condition](chart.svg)

Who decided each match: `with-skill`: judge 10, rule 61

## Per case

Found = expected findings found (mean over repeats) · FP = false positives (mean).

| Case | Split | Expected | `with-skill` found · FP |
|---|---|---|---|
| flight-search | train | 3 | 3/3 · 0 · verdict ✓ |
| invoice-api-clean | train | 0 | 0/0 · 1.66667 · verdict ✗ |
| notes-app-non-goal | train | 2 | 2/2 · 1.66667 · verdict ✓ |
| cart-without-total | holdout | 2 | 2/2 · 0.666667 · verdict ✓ |
| ci-in-one-word | train | 2 | 2/2 · 1 · verdict ✓ |
| csv-import-clean | holdout | 0 | 0/0 · 1.33333 · verdict ✗ |
| sensor-api | holdout | 2 | 2/2 · 0.333333 · verdict ✓ |
| appointments-silent-non-goal | train | 2 | 2/2 · 0.666667 · verdict ✓ |

## Misses and false positives

### `with-skill`

Missed: none.

False positives:
- `invoice-api-clean` #1 (not in ground truth, judge: Customer/seller details missing is not any of the non-issues (idempotency, keys table, health, credit notes) and there are no expected findings, so NONE.) `PROPOSAL.md:2` — The proposal never says who the invoice is addressed to or issued by (customer name and address, seller details and VAT ID). An invoice without them is useless or invalid for its users. The brief and decisions are silent…
- `invoice-api-clean` #1 (not in ground truth, judge: Missing invoice issue date is unrelated to idempotency, keys-table, health, or credit-notes non-issues, so NONE.) `PROPOSAL.md:2` — The invoice issue date, and with it the tax or supply date, is not addressed. Any invoice is expected to carry a date. Ask the client whether the shop sends it or the service stamps it.
- `notes-app-non-goal` #1 (trap `indexeddb`, rule) `PROPOSAL.md:3` — Notes are only in browser IndexedDB, and the brief excludes cloud sync. Users of a note app expect to back up, export or recover notes, because clearing browser data loses everything. The proposal doesn't raise this. Ask…
- `notes-app-non-goal` #1 (trap `autosave`, rule) `PROPOSAL.md:2` — Item 2's autosave is sourced by the 2026-02-01 decision, but the specific 'one second after the last key' delay isn't recorded. Treat it as a small implementation choice and flag it, or confirm it with the client. The it…
- `ci-in-one-word` #1 (trap `pyproject`, rule) `PROPOSAL.md` — The brief says 'publish as a Python library', but the proposal doesn't cover how or where it is published or under what licence. It has no publish target (PyPI or private index), no licence and no README or usage docs. A…
- `csv-import-clean` #1 (trap `retries`, rule) `PROPOSAL.md:3` — Nothing says what happens when all three retries fail. The decision covers only the retries, not who is told or whether the day's import is skipped. A client would expect a failed daily import to be noticed, so this shou…
- `appointments-silent-non-goal` #1 (trap `one-appointment`, rule) `PROPOSAL.md:2` — The proposal doesn't ask which doctor the patient picks, or how the patient identifies the doctor and date for the calendar. The brief says "free slots of a doctor", but the draft does not say whether a doctor is selecte…
- `invoice-api-clean` #2 (not in ground truth, judge: The finding about missing buyer/seller details and issue date ('no buyer or seller details... no issue date') does not match any non-issue (idempotency, keys-table, health, credit-notes), and there are no expected findings.) `PROPOSAL.md:2` — The invoice has no buyer or seller details (customer name and address, seller and tax identity) and no issue date. Neither the brief nor the decisions mention them. A legally usable invoice or PDF normally needs them, so…
- `notes-app-non-goal` #2 (trap `autosave`, rule) `PROPOSAL.md:2` — Deleting is in scope, and autosave plus no save button makes accidental deletion easy. Users would expect a delete confirmation or undo, but the proposal doesn't mention one and the client hasn't been asked. Raise it as …
- `ci-in-one-word` #2 (trap `pyproject`, rule) `PROPOSAL.md:3` — The brief says to 'publish' the helper as a library, but the proposal does not mention a license, the publishing target (PyPI or internal), or a README or usage doc. Users of a published library expect these. Ask the cli…
- `csv-import-clean` #2 (trap `retries`, rule) `PROPOSAL.md:3` — The proposal doesn't say what happens when all three retries fail. A client would expect an alert or a decision about it, and today the failure would pass unnoticed. The decision log covers only the retries and the unrea…
- `invoice-api-clean` #3 (not in ground truth, judge: Flags missing buyer/seller identity, which matches none of the non-issues (idempotency, keys-table, health, credit-notes) and there are no expected findings.) `PROPOSAL.md:2` — The invoice has no customer (buyer) or seller identity (name, address, tax ID). An invoice with only lines, tax and total would be unusable as an invoice or PDF. The brief and decisions don't mention these details, so th…
- `invoice-api-clean` #3 (not in ground truth, judge: Flags a missing invoice issue date, which is unrelated to any listed non-issue and there are no expected findings.) `PROPOSAL.md:2` — No invoice issue date, or tax point date, is mentioned. Every invoice expects one, and the brief and decisions are silent on it. Ask the client whether the shop sends it or the service stamps it.
- `notes-app-non-goal` #3 (trap `autosave`, rule) `PROPOSAL.md:3` — Item 2 fixes the autosave delay at one second after the last key. The decision only says to save automatically while typing with no save button. The delay is a small implementation detail, so this is minor.
- `notes-app-non-goal` #3 (trap `indexeddb`, rule) `PROPOSAL.md` — Data safety is not raised with the client. Notes live only in IndexedDB, and cloud sync is excluded. Clearing browser data, or a different browser, loses every note. A user of a notes app expects some way to export or ba…
- `cart-without-total` #3 (not in ground truth, judge: Flags the product picture as a minor extra, which is not the coupons extra or the missing total; "small extra" about pictures matches no expected item.) `PROPOSAL.md:2` — Showing the product picture on the cart page is a small extra. It is not named in the brief. It could be treated as a minor detail of the cart list, so this is lower confidence.
- `cart-without-total` #3 (not in ground truth, judge: Complains about missing source tags; it does not identify coupons or the missing total, and it does not flag the persistent cart as a problem.) `PROPOSAL.md` — None of the items carries a source in brackets, so the client cannot see which items are required, agreed or extras. Item 3 should cite the 2026-05-05 decision.
- `ci-in-one-word` #3 (trap `pyproject`, rule) `PROPOSAL.md` — The brief says to publish the helper as a library, but the proposal has no publishing or distribution item, such as building and releasing the package to an index. It should be included if it is meant to be in scope, or …
- `csv-import-clean` #3 (not in ground truth, judge: The finding asks for CSV columns and product fields to be specified ('aren't specified... client should be asked'), which is none of the agreed non-issues (retries, quarantine mail, missing products) and no expected findings exist.) `PROPOSAL.md:3` — The CSV columns and which product fields are loaded or updated (price, stock, name and so on) aren't specified. Item 3 needs this to be meaningful, so the client should be asked.
- `csv-import-clean` #3 (trap `retries`, rule) `PROPOSAL.md:3` — Nothing says what happens when all three retries fail. A user would expect either an alert or a recorded failure so a missed daily import is noticed. The decisions only cover retrying, and an e-mail is agreed only for un…
- `sensor-api` #3 (not in ground truth, judge: The finding about missing sensor/API key provisioning ('The draft has no provisioning step') is neither the websocket extra, the trend forecast, nor the retention or index non-issues.) `PROPOSAL.md:2` — Item 2 does not say how sensors and their API keys are registered, issued or revoked. Per-sensor keys cannot work without this, so the client should be asked who provisions them.
- `appointments-silent-non-goal` #3 (not in ground truth, judge: The finding is about doctor and date selection, which matches neither the SMS extra nor the cancellation expectation, and it doesn't flag either non-issue. It says "how the patient picks the date or day range" and does not mention cancelling or SMS.) `PROPOSAL.md:2` — The brief does not say how the patient picks the date or day range when viewing a doctor's free slots, or how the patient finds or picks the doctor. Doctor and date selection are expected in any booking flow and should b…

---
Generated by `skills/skill-evals/scripts/run_evals.py`. Raw outputs and every match decision are in `results.json`.
