# Decisions
- 2026-04-10 (client): creating an invoice takes an `Idempotency-Key` header; the shop retries on timeouts.
- 2026-04-11 (client): invoices cannot be edited or deleted; a mistake is corrected with a credit note, in a later phase.
- 2026-04-11 (client): one currency (EUR), one tax rate per line.
- 2026-04-12 (client): the shop assigns the invoice number and sends it with the order.
