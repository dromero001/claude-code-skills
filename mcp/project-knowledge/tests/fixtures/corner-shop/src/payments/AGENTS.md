# Payments module rules

- Every call to the payment provider carries the order's idempotency key; a retry reuses the same key.
- Never log card data or the provider's raw responses.
