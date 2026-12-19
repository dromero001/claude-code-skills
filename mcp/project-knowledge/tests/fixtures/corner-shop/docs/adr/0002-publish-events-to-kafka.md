# 2. Publish domain events directly to Kafka

- Status: superseded by [ADR-0005](0005-transactional-outbox.md)
- Date: 2026-09-10

## Context

The warehouse and the e-mail service need to know when an order is paid or a shipment leaves the shop.

## Decision

The sales module publishes `OrderPaid` and `ShipmentDispatched` to Kafka right after committing its database
transaction.

## Consequences

- Simple to build: one call after the commit.
- If the process dies between the commit and the publish, the event is lost.
