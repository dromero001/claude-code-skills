# 3. Money as an integer number of cents

- Status: accepted
- Date: 2026-09-12

## Context

Floating-point numbers cannot represent most decimal amounts, and a rounding error in a price or a refund is a
defect, not a cosmetic issue.

## Decision

- Amounts are `Money(cents: Long, currency)`; `Double` and `Float` never hold money.
- Percentages (discounts, VAT) are applied once, at the end, rounding half-even to the cent.

## Consequences

- Totals add up exactly, and the database stores `BIGINT` cents.
- Display code must format cents for the customer's locale.
