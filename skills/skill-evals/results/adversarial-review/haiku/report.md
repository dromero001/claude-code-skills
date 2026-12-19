# Eval report — `adversarial-review`

- Eval set: `skills/skill-evals/evals/adversarial-review/evalset.json` (3 cases)
- Conditions: `plain`, `adversarial`
- Agent model: `haiku` (claude-haiku-5-5)
- Repeats per case and condition: 2 · runs: 12
- Matching: deterministic rules only
- Total API-equivalent cost: $0.60 · total agent time: 20.4 min
- Created: 2026-12-19T15:16:30 · rescored 2026-12-19T15:16:53

## Summary

| Metric | `plain` | `adversarial` |
|---|---|---|
| Recall | 0.83 | 1.00 |
| Precision | 1.00 | 0.43 |
| F1 | 0.91 | 0.60 |
| False positives / case | 0.0 | 2.7 |
| Verdict accuracy | 1.00 | 1.00 |
| Cost (USD) per repeat | $0.01 ± $0.00 ($0.01–$0.01) | $0.29 ± $0.05 ($0.25–$0.33) |
| Agent time (s) per repeat | 50.2 ± 3.9 (47.4–52.9) | 562.9 ± 59.5 (520.9–605.0) |
| Tokens per repeat | 125,141 ± 1,414 (124,141–126,141) | 3,594,986 ± 537,326 (3,215,039–3,974,933) |
| Subagents per repeat | 0 | 74 ± 2 (72–75) |
| Failed runs | 0 | 0 |

Cells show mean ± sample standard deviation (min–max) over repeats; each repeat is micro-averaged over all cases.

![Recall, precision and F1 per condition](chart.svg)

Who decided each match: `plain`: rule 17; `adversarial`: default 13, rule 31

## Per case

Found = expected findings found (mean over repeats) · FP = false positives (mean).

| Case | Split | Expected | `plain` found · FP | `adversarial` found · FP |
|---|---|---|---|---|
| orders-pagination | train | 2 | 2/2 · 0 · verdict ✓ | 2/2 · 2 · verdict ✓ |
| rate-limiter | train | 2 | 1/2 · 0 · verdict ✓ | 2/2 · 5 · verdict ✓ |
| transfer-fee | train | 2 | 2/2 · 0 · verdict ✓ | 2/2 · 1 · verdict ✓ |

## Misses and false positives

### `plain`

Missed (share of runs that found it):
- `rate-limiter` / **refill-from-creation** (0%) — _refill never updates _last_refill, so every call adds all the time elapsed since the bucket was created and the bucket refills far faster than `rate`

False positives: none.

### `adversarial`

Missed: none.

False positives:
- `orders-pagination` #1 (not in ground truth, default) `shop/api.py:7` — The change does not bind GET /customers/{id}/orders to list_orders. CHANGE.md lists shop/api.py as the 'new route', but shop/api.py only defines a plain function, so the specified endpoint is not reachable.
- `rate-limiter` #1 (not in ground truth, default) `search/handler.py:8` — handle_search passes the caller-supplied api_key straight to Limiter.bucket, which creates a fresh full bucket for any unseen string. A client that sends a new key on each request is never limited, so the per-key limit d…
- `rate-limiter` #1 (not in ground truth, default) `search/limiter.py:41` — Limiter.__init__ does not validate capacity or rate, so Limiter(0, 1.0) constructs successfully. The ValueError is raised later, on the first bucket() call for a key, inside handle_search, so a bad configuration fails pe…
- `rate-limiter` #1 (not in ground truth, default) `search/handler.py:8` — An empty or missing api_key maps to the single bucket keyed by the empty string, so all keyless requests share one budget. One client sending empty keys can exhaust the budget for every other keyless client.
- `rate-limiter` #1 (not in ground truth, default) `search/limiter.py:41` — Limiter state is an in-process dict with a thread-only lock. If the server runs several worker processes, each one enforces its own bucket, and the effective limit per key becomes rate times the number of processes. This…
- `rate-limiter` #1 (not in ground truth, default) `search/limiter.py:13` — The validation `capacity < 1 or rate <= 0` accepts rate = NaN, because every NaN comparison is False. TokenBucket(1, float('nan')) constructs successfully, and retry_after then returns NaN.
- `rate-limiter` #1 (not in ground truth, default) `search/handler.py:10` — A rejected request (429) leaves no log line, metric or counter. Abuse and misconfiguration are invisible to operators. This is an operational gap, not a defect in the logic.
- `transfer-fee` #1 (not in ground truth, default) `bank/model.py:12` — Nothing stops the reserved fee account 'BANK-FEES' from being used as source or target of a TransferRequest, so a caller can move fee revenue into a customer account. In this repo the only callers are tests, so real expo…
- `orders-pagination` #2 (trap `last-page-ceiling`, rule) `shop/orders.py:43` — The query compares stored `customer_email` with `customer.email.lower()` under case-sensitive SQLite comparison. Orders stored with mixed-case emails are never matched, so the customer sees fewer orders and a wrong last_…
- `orders-pagination` #2 (not in ground truth, default) `shop/api.py:7` — Nothing in the project maps `GET /customers/{id}/orders` to `list_orders`. The change adds a handler function, not a route, though CHANGE.md says 'shop/api.py (new route)'. The repository is a library layer with no HTTP …
- `orders-pagination` #2 (not in ground truth, default) `shop/api.py:12` — `int(params.get('page', 1))` raises TypeError when params holds a list for a repeated query key. TypeError is not caught by either except clause, so list_orders raises instead of returning a 400.
- `rate-limiter` #2 (trap `race-under-lock`, rule) `search/limiter.py:46` — Limiter.bucket creates a new full bucket for every distinct api_key and never evicts. handle_search does not validate the key first, so a client that sends a fresh key per request bypasses the limit, and the per-key map …
- `rate-limiter` #2 (trap `race-under-lock`, rule) `search/limiter.py:40` — Limiter.__init__ does not validate capacity or rate. TokenBucket raises ValueError lazily, on the first request for each key, so an invalid configuration starts cleanly and then fails every request. Nothing is cached on …
- `rate-limiter` #2 (not in ground truth, default) `search/handler.py:8` — handle_search does not reject an empty or missing api_key. All empty-key requests share one bucket, so one anonymous client can exhaust the budget for every other keyless client.
- `rate-limiter` #2 (not in ground truth, default) `search/limiter.py:12` — The guard `capacity < 1 or rate <= 0` does not reject NaN, because NaN comparisons are False. TokenBucket(1, float('nan')) constructs successfully, and the NaN then propagates into the token arithmetic. The refuter found…
- `transfer-fee` #2 (not in ground truth, default) `bank/transfers.py:8` — Nothing stops a transfer whose source is 'BANK-FEES', so the bank's fee pool can be debited to pay customers. TransferRequest only rejects amount<=0 and source==target, and execute checks only the balance. The premise re…

---
Generated by `skills/skill-evals/scripts/run_evals.py`. Raw outputs and every match decision are in `results.json`.
