# Eval report — `skills/hexagonal-check`

- Eval set: `skills/skill-evals/evals/hexagonal-check/evalset.json` (10 cases)
- Conditions: `baseline`, `with-skill`
- Agent model: `sonnet` (claude-sonnet-5-5)
- Repeats per case and condition: 2 · runs: 40
- Matching: deterministic rules only
- Total API-equivalent cost: $2.04 · total agent time: 7.8 min
- Created: 2026-12-19T14:47:27

## Summary

| Metric | `baseline` | `with-skill` |
|---|---|---|
| Recall | 0.82 | 1.00 |
| Precision | 0.78 ± 0.05 (0.75–0.82) | 0.71 ± 0.03 (0.69–0.73) |
| F1 | 0.80 ± 0.03 (0.78–0.82) | 0.83 ± 0.02 (0.81–0.85) |
| False positives / case | 0.2 ± 0.1 (0.2–0.3) | 0.5 ± 0.1 (0.4–0.5) |
| Verdict accuracy | 0.90 | 1.00 |
| Cost (USD) per repeat | $0.44 ± $0.00 ($0.44–$0.44) | $0.58 ± $0.01 ($0.58–$0.59) |
| Agent time (s) per repeat | 115.6 ± 0.8 (115.0–116.1) | 117.5 ± 0.9 (116.9–118.1) |
| Tokens per repeat | 376,272 ± 6,505 (371,673–380,872) | 512,187 ± 14,128 (502,197–522,177) |
| Failed runs | 0 | 0 |

Cells show mean ± sample standard deviation (min–max) over repeats; each repeat is micro-averaged over all cases.

![Recall, precision and F1 per condition](chart.svg)

Who decided each match: `baseline`: default 5, rule 26; `with-skill`: default 6, rule 35

## Per case

Found = expected findings found (mean over repeats) · FP = false positives (mean).

| Case | Split | Expected | `baseline` found · FP | `with-skill` found · FP |
|---|---|---|---|---|
| kotlin-usecase-imports-adapter | train | 1 | 1/1 · 0 · verdict ✓ | 1/1 · 0.5 · verdict ✓ |
| java-jpa-entity-in-domain | train | 1 | 1/1 · 0 · verdict ✓ | 1/1 · 0 · verdict ✓ |
| kotlin-controller-skips-use-case | train | 2 | 2/2 · 0 · verdict ✓ | 2/2 · 1 · verdict ✓ |
| ts-static-clock-and-ids | holdout | 2 | 0/2 · 0 · verdict ✗ | 2/2 · 1.5 · verdict ✓ |
| python-healthy | train | 0 | 0/0 · 0 · verdict ✓ | 0/0 · 0 · verdict ✓ |
| java-adr-tradeoff | train | 1 | 1/1 · 0 · verdict ✓ | 1/1 · 0 · verdict ✓ |
| ts-port-is-orm-repository | train | 2 | 2/2 · 2 · verdict ✓ | 2/2 · 1 · verdict ✓ |
| python-spanish-infra-exception-leak | holdout | 1 | 1/1 · 0 · verdict ✓ | 1/1 · 0 · verdict ✓ |
| kotlin-healthy-multimodule | holdout | 0 | 0/0 · 0 · verdict ✓ | 0/0 · 0 · verdict ✓ |
| java-jackson-in-domain | train | 1 | 1/1 · 0.5 · verdict ✓ | 1/1 · 0.5 · verdict ✓ |

## Misses and false positives

### `baseline`

Missed (share of runs that found it):
- `ts-static-clock-and-ids` / **random-id-in-domain** (0%) — Booking.create (domain) generates its id with crypto.randomUUID(); ids should come through a port or a parameter
- `ts-static-clock-and-ids` / **static-clock-in-core** (0%) — the core reads the system clock directly: new Date() in Booking.create and Date.now() in BookRoom; time should come through a clock port or a parameter

False positives:
- `ts-port-is-orm-repository` #1 (not in ground truth, default) `src/domain/price.ts:11` — The domain has only a Price value object. The product aggregate is the ORM entity, and the application service orchestrates the price rules and state changes on it. This follows from the port and entity leak above, so fi…
- `ts-port-is-orm-repository` #1 (not in ground truth, default) `src/adapters/http/price-routes.ts:13` — The HTTP adapter imports the domain InvalidPrice error directly. It also handles a domain-rule violation thrown from the application layer, which is an application-level error. This is minor, because adapters may depend …
- `ts-port-is-orm-repository` #2 (not in ground truth, default) `src/domain/price.ts` — The domain has only a Price value object. The product state lives in the ORM-annotated ProductEntity, so the persistence entity serves as the domain model. The price-change rule is orchestrated in the use case, not in a …
- `ts-port-is-orm-repository` #2 (not in ground truth, default) `src/adapters/http/price-routes.ts:3` — The HTTP adapter imports the concrete UpdatePrice class instead of an inbound port interface. A violated business rule (a price drop of more than half) is signalled with the domain InvalidPrice error from inside the appl…
- `java-jackson-in-domain` #2 (not in ground truth, default) `src/main/java/com/acme/customers/adapter/web/CustomerController.java:19` — The controller depends on the concrete application class RegisterCustomer. There is no inbound port interface (use case) for the adapter to call.

### `with-skill`

Missed: none.

False positives:
- `kotlin-usecase-imports-adapter` #1 (trap `wiring-knows-everything`, rule) `src/main/kotlin/com/acme/bank/config/Wiring.kt:12` — Wiring exposes and injects the concrete PostgresAccountRepository bean type. It never binds the LoadAccount and SaveAccount ports, so the use case cannot be given another adapter. This follows from the TransferMoney viol…
- `kotlin-controller-skips-use-case` #1 (trap `time-from-driving-adapter`, rule) `src/main/kotlin/com/acme/library/adapter/web/LoanController.kt:45` — The controller reads the clock directly with LocalDate.now() in both handlers. Time should reach the inside through a Clock port or a parameter that the use case owns.
- `ts-static-clock-and-ids` #1 (not in ground truth, default) `src/adapters/http/booking-routes.ts:11` — The HTTP adapter returns a response built directly from the domain Booking and its behavior (checkOut()), and it imports a domain error directly. This is a mild boundary leak rather than a clear dependency violation.
- `ts-static-clock-and-ids` #1 (not in ground truth, default) `src/application/book-room.ts:4` — RoomTaken is declared inside the use case file and the HTTP adapter imports the use case class and error from there instead of an input port interface. No input port exists for BookRoom.
- `ts-port-is-orm-repository` #1 (not in ground truth, default) `src/main.ts:13` — The bootstrap wires the use case straight to a TypeORM repository, with no adapter implementing a port. This follows from the framework type being used as the port.
- `kotlin-controller-skips-use-case` #2 (not in ground truth, default) `src/main/kotlin/com/acme/library/domain/Loan.kt:9` — The LoanLimitReached message hard-codes "3 loans" instead of using MAX_ACTIVE_LOANS. The message and the rule can drift apart.
- `ts-static-clock-and-ids` #2 (not in ground truth, default) `src/application/book-room.ts:15` — Room availability is a business rule, but the check and the save are two separate calls through two ports. That is a race (check-then-act) with no transaction boundary in the use case. The Postgres adapter implements bot…
- `ts-port-is-orm-repository` #2 (not in ground truth, default) `src/main.ts:13` — The wiring passes the raw TypeORM repository as the port. There is no adapter that implements an application-defined port, and no mapper between the entity and the domain.
- `java-jackson-in-domain` #2 (trap `jackson-in-messaging-adapter`, rule) `src/main/java/com/acme/customers/adapter/messaging/KafkaCustomerEvents.java:4` — The CustomerEvents port is declared in terms of the domain Customer entity. The Kafka adapter builds its own JSON payload from the entity. This is acceptable on its own and is not a violation.

---
Generated by `skills/skill-evals/scripts/run_evals.py`. Raw outputs and every match decision are in `results.json`.
