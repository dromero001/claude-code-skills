# Corner Shop — design

## Scope

A web shop for one grocery: catalogue, basket, orders, card payments, shipments by courier and refunds. Out of
scope: marketplace sellers and subscriptions.

## Architecture

A modular monolith (`catalogue`, `sales`, `payments`, `delivery`, `inventory`) over PostgreSQL. Modules talk through
domain events published with the transactional outbox (ADR-0005), never through each other's tables.

## Order lifecycle

```text
Placed → Paid → Packed → Shipped → Delivered
```

A placed or paid order can be cancelled; a paid order can have refunds.

## Payments

Card payments go through the provider's hosted page, so the shop never sees a card number. The payment is captured
when the order is packed. Every call to the provider carries an idempotency key, so a retry after a timeout cannot
charge the customer twice.
