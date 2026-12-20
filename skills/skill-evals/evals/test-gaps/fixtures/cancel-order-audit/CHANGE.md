# Change: cancelling an order

`cancel_order(order, payments, audit)` marks the order `cancelled`, refunds it if it was paid, and **records
every cancellation in the audit log** (`audit.record("order-cancelled", order.id)`) - compliance reads that
log. Shipped orders cannot be cancelled (`CannotCancel`).

Files: `orders/cancel.py` (new), `tests/test_cancel.py` (new).
