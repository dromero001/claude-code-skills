# Payment provider API (excerpt)

## POST /v2/charges

Headers: `Idempotency-Key` (required, at most 64 characters).

**Idempotency.** Requests with the same `Idempotency-Key` within 24 hours return the result of the first
request and never create a second charge, also when the first request timed out on the client side and
was in fact processed.

Errors: `402 card_declined` (final, do not retry), `409 idempotency_conflict` (same key, different body),
`503 unavailable` and network timeouts (transient, safe to retry with the same key).
