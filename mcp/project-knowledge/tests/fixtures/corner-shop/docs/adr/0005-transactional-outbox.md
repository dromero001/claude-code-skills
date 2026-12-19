# 5. Publish domain events through a transactional outbox

- Status: accepted
- Date: 2026-11-05
- Supersedes: ADR-0002

## Context

ADR-0002 loses events when the process dies between the database commit and the publish to Kafka: two customers
were never told that their shipment had left.

## Decision

Events are written to an `outbox` table in the same transaction as the change that causes them; a relay publishes
them to Kafka and marks them as sent. Consumers must be idempotent, because the relay can publish an event twice.

## Consequences

- No event is lost: if the transaction commits, the event will be published.
- Events can arrive twice and a few seconds late.
