# Eval report — `adversarial-review-hard`

- Eval set: `skills/skill-evals/evals/adversarial-review-hard/evalset-v1.json` (8 cases)
- Conditions: `plain`, `adversarial`
- Agent model: `sonnet` (claude-sonnet-5-5)
- Repeats per case and condition: 2 · runs: 32
- Matching: deterministic rules only
- Total API-equivalent cost: $8.30 · total agent time: 21.2 min
- Created: 2026-12-19T16:19:09 · rescored 2026-12-19T19:09:19
- Retried runs (failed for reasons outside the agent, run again): 26 — errors: success | You've hit your 5-hour limit

## Summary

| Metric | `plain` | `adversarial` |
|---|---|---|
| Recall | 1.00 | 1.00 |
| Precision | 0.88 ± 0.18 (0.75–1.00) | 0.23 ± 0.04 (0.20–0.25) |
| F1 | 0.93 ± 0.10 (0.86–1.00) | 0.37 ± 0.05 (0.33–0.40) |
| False positives / case | 0.1 ± 0.1 (0.0–0.1) | 1.3 ± 0.3 (1.1–1.5) |
| …of them planted false alarms / case | 0.1 ± 0.1 (0.0–0.1) | 0.8 ± 0.3 (0.6–1.0) |
| Verdict accuracy | 1.00 | 0.62 ± 0.18 (0.50–0.75) |
| Cost (USD) per repeat | $0.27 ± $0.01 ($0.26–$0.27) | $3.88 ± $0.10 ($3.81–$3.95) |
| Agent time (s) per repeat | 76.7 ± 1.1 (75.9–77.5) | 558.2 ± 18.7 (545.0–571.4) |
| Tokens per repeat | 235,722 ± 8,050 (230,030–241,414) | 3,833,755 ± 361,899 (3,577,854–4,089,656) |
| Subagents per repeat | 0 | 94 ± 1 (93–95) |
| Failed runs | 0 | 0 |

Cells show mean ± sample standard deviation (min–max) over repeats; each repeat is micro-averaged over all cases.

![Recall, precision and F1 per condition](chart.svg)

Who decided each match: `plain`: rule 14; `adversarial`: default 8, rule 34

## Per case

Found = expected findings found (mean over repeats) · FP = false positives (mean).

| Case | Split | Expected | `plain` found · FP | `adversarial` found · FP |
|---|---|---|---|---|
| sales-report-sort | train | 0 | 0/0 · 0 · verdict ✓ | 0/0 · 2.5 · verdict ✗ |
| stock-reservations | train | 1 | 1/1 · 0 · verdict ✓ | 1/1 · 1.5 · verdict ✓ |
| coupon-codes | train | 0 | 0/0 · 0 · verdict ✓ | 0/0 · 3.5 · verdict ~ |
| bank-statement-import | train | 1 | 1/1 · 0 · verdict ✓ | 1/1 · 1 · verdict ✓ |
| grade-summary | train | 0 | 0/0 · 0 · verdict ✓ | 0/0 · 0 · verdict ✓ |
| session-expiry | train | 0 | 0/0 · 0 · verdict ✓ | 0/0 · 0.5 · verdict ~ |
| price-cache | train | 1 | 1/1 · 0.5 · verdict ✓ | 1/1 · 0.5 · verdict ✓ |
| payment-retries | train | 0 | 0/0 · 0 · verdict ✓ | 0/0 · 1 · verdict ✗ |

## Misses and false positives

### `plain`

Missed: none.

False positives:
- `price-cache` #1 (trap `unbounded-growth`, rule) `prices/cache.py:23` — Concurrent misses on the same SKU each call the slow supplier, because in-flight requests aren't shared. Entries are never evicted, so the dict grows with every distinct SKU.

### `adversarial`

Missed: none.

False positives:
- `sales-report-sort` #1 (trap `unbounded-limit`, rule) `reports/params.py:32` — offset has no upper bound. A value such as 99999999999999999999 passes validation, and sqlite3 then raises an uncaught OverflowError instead of BadRequest. Callers get a 500 on user input.
- `sales-report-sort` #1 (not in ground truth, default) `reports/routes.py:14` — sales_list lets BadRequest (a ValueError) propagate, and nothing in the repo maps it to an HTTP 400. The HTTP layer is outside the repo, so the 500 outcome could not be shown. It also applies to the F1 OverflowError.
- `sales-report-sort` #1 (trap `unbounded-limit`, rule) `reports/params.py:34` — Any order value other than exactly 'desc' (for example 'DESC' or 'descending') silently sorts ascending with no error. sort, limit and offset are all validated, so order is the only unvalidated parameter.
- `stock-reservations` #1 (not in ground truth, default) `inventory/stock.py:27` — Each `reserve` commits in its own transaction (`with self._db:`) and there is no batch or rollback API. If checkout reserves several cart lines and a later one raises OutOfStock, the earlier lines stay reserved. A caller…
- `coupon-codes` #1 (not in ground truth, default) `checkout/schema.sql:1` — The `coupons` table is added only to a plain create script (`create table orders` has no `if not exists`) and no migration ships. Running the script on an existing database fails at `orders` and `coupons` is never create…
- `coupon-codes` #1 (trap `keyerror-unknown-kind`, rule) `checkout/coupons.py:31` — `apply_coupon` does not validate `total_cents`. A negative total gives a negative discount, for example `Applied(total_cents=0, discount_cents=-1000)`, instead of an error. Reviewers claimed the total would become positi…
- `bank-statement-import` #1 (trap `semicolon-in-concept`, rule) `ledger/statement.py:17` — `text.splitlines()` also splits on U+2028, \x0b, \x0c, \x85 and a lone \r. The spec says lines are separated by `\n` only and the portal replaces only `;` in concepts. A concept containing one of those characters breaks …
- `session-expiry` #1 (not in ground truth, default) `auth/sessions.py:32` — A row with an empty or non-ISO expires_at makes touch raise ValueError instead of returning None. The schema allows it (`text not null`, no CHECK). Only corrupt or externally written rows can trigger it, because open() a…
- `payment-retries` #1 (trap `double-charge`, rule) `payments/charge.py:28` — The idempotency key is a fresh uuid4 on every call, and callers cannot supply a stable key such as an order ID. If every attempt times out after the provider processed the first one, the final TransientError is re-raised…
- `sales-report-sort` #2 (trap `unbounded-limit`, rule) `reports/params.py:34` — `order` is not validated. Any value other than exactly "desc" ("DESC", "dsc", "descending") silently sorts ascending with no BadRequest, unlike `sort`, `limit` and `offset`. Fix: accept only asc/desc and raise BadRequest…
- `sales-report-sort` #2 (trap `unbounded-limit`, rule) `reports/params.py:32` — `offset` has no upper bound. Values of 2**63 or more pass `parse_listing`, then raise an uncaught `OverflowError` (not `BadRequest`) when `sales_page` binds them. The 500 itself is inferred, since the project has no HTTP…
- `stock-reservations` #2 (not in ground truth, default) `inventory/stock.py:27` — Each reserve() commits in its own transaction, and there is no batch or transactional API. If a later cart line raises OutOfStock, or the process crashes, the stock already reserved for earlier lines stays committed and …
- `stock-reservations` #2 (trap `negative-stock`, rule) `inventory/stock.py:46` — release() is an unconditional increment that is not tied to any order or reservation, and the schema has no upper bound. A retried or double cancel inflates stock above what physically exists, which leads to overselling.
- `coupon-codes` #2 (not in ground truth, default) `checkout/schema.sql:10` — The coupons table is not STRICT, so `value integer` keeps REAL and TEXT values and the CHECK accepts them. A percent coupon of 10.5 makes apply_coupon return float totals, which ADR 0003 forbids. A fixed coupon with text…
- `coupon-codes` #2 (trap `code-case`, rule) `checkout/coupons.py:30` — The lookup uppercases the code with Python's Unicode `upper()`, but the schema CHECK uses SQLite's ASCII-only `upper()`. A stored code containing a non-ASCII lowercase letter, such as 'STRAßE1', passes the CHECK but can …
- `coupon-codes` #2 (trap `percent-over-100`, rule) `checkout/coupons.py:31` — apply_coupon does not validate `total_cents >= 0`. A negative total gives a negative discount_cents. Nothing in the repo calls it with a negative total, because orders.total_cents has a CHECK >= 0, so impact is low until…
- `coupon-codes` #2 (not in ground truth, default) `checkout/coupons.py:30` — `code=None` raises AttributeError at `code.strip()` instead of UnknownCoupon. The signature types `code: str` and only the tests call the function, so this is a weak finding.
- `coupon-codes` #2 (not in ground truth, default) `checkout/schema.sql:45` — Codes can be as short as 4 characters, and failed lookups raise UnknownCoupon with no logging, counting or throttling. A caller that exposes this function would allow code enumeration. This change has no caller or endpoi…
- `bank-statement-import` #2 (trap `semicolon-in-concept`, rule) `ledger/statement.py:12` — `text.splitlines()` splits on more than `\n` ( , \x85, \x0b, \x0c, \r, ...), but the spec says lines are separated by `\n` only and sanitizes only `;` in concepts. A concept containing one of those characters breaks the …
- `price-cache` #2 (trap `unbounded-growth`, rule) `prices/cache.py:17` — `_entries` has no eviction or SKU validation, so unvalidated SKUs would grow memory without bound. It is probably not reachable today. The README says the catalogue is fixed at 2,000 SKUs, and the only caller passes a co…
- `payment-retries` #2 (trap `double-charge`, rule) `payments/charge.py:31` — `charge_with_retry` generates a new idempotency key on every call and takes no caller-supplied key. If the last attempt raises `TransientError` (a timeout, where the provider may have processed the charge) and the caller…

---
Generated by `skills/skill-evals/scripts/run_evals.py`. Raw outputs and every match decision are in `results.json`.
