# ADR 5. A table with the counter

Accepted, 2026-04-20.

The last number of each year lives in a table and is increased in the same transaction that inserts the invoice. We do not use a database
sequence because a sequence does not go back when the transaction is cancelled, and that leaves gaps, which the tax office does not
accept.

The price is that two invoices cannot be issued at the same moment: the second waits for the first. We issue about 40 a day.
