# Proposal
1. `POST /invoices` creates the invoice of an order, with the number the shop sends, its lines, tax per line and total, in EUR.
2. `Idempotency-Key` header on `POST /invoices`; repeating a key returns the first invoice.
3. A table of used keys with the invoice each one created.
4. `GET /invoices/{id}.pdf` downloads the PDF.
5. `GET /health` answers 200 when the service is up.

Out of this phase: credit notes.
