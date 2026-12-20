# corner-shop

Online shop back end (Kotlin).

## How checkout works

1. The customer fills the basket; nothing is reserved yet.
2. At checkout the customer pays.
3. When the payment is confirmed, stock is taken for every line and the order is created.

If two customers buy the last unit at the same time, the second payment is refunded automatically.
