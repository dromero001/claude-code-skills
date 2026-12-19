---
status: proposed
date: 2026-12-01
deciders: shop team
---

# Detect missed payment webhooks

## Context and Problem Statement

The payment provider calls our webhook when a payment is captured. If the shop is down, the provider gives up after
three attempts and the order stays unpaid in our system although the customer was charged.

## Considered Options

* Ask the provider to retry for longer
* Poll the provider every minute
* Reconcile every night against the provider's settlement report

## Decision Outcome

Chosen option: "Reconcile every night", because it also catches webhooks that never arrived at all.

### Consequences

* Good, because no captured payment stays unnoticed for more than a day.
* Bad, because a customer may wait until the next morning for the confirmation e-mail.
