# 4. Spring annotations in the application layer

Status: accepted (2026-02-11)

## Context

Our use cases need transactions. Declaring them by hand through a `UnitOfWork` port doubled the code of every
use case for no benefit we could name: this service will not leave Spring.

## Decision

Use case classes in `application` may carry `@Service` and `@Transactional` (from
`org.springframework.stereotype` and `org.springframework.transaction.annotation`). Nothing else from Spring
is allowed in `application`, and nothing from Spring at all in `domain`. In particular, use cases reach
other services only through output ports; HTTP clients live in adapters.

## Consequences

The application layer is not framework-free; the architecture test allows exactly these two annotations there.
