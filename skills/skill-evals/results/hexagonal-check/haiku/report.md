# Eval report — `skills/hexagonal-check`

- Eval set: `skills/skill-evals/evals/hexagonal-check/evalset.json` (10 cases)
- Conditions: `baseline`, `with-skill`
- Agent model: `haiku` (claude-haiku-5-5)
- Repeats per case and condition: 2 · runs: 40
- Matching: deterministic rules only
- Total API-equivalent cost: $0.15 · total agent time: 10.2 min
- Created: 2026-12-19T14:53:43

## Summary

| Metric | `baseline` | `with-skill` |
|---|---|---|
| Recall | 1.00 | 1.00 |
| Precision | 0.78 ± 0.19 (0.65–0.92) | 0.76 ± 0.04 (0.73–0.79) |
| F1 | 0.87 ± 0.12 (0.79–0.96) | 0.86 ± 0.02 (0.85–0.88) |
| False positives / case | 0.3 ± 0.4 (0.1–0.6) | 0.3 ± 0.1 (0.3–0.4) |
| Verdict accuracy | 0.95 ± 0.07 (0.90–1.00) | 0.95 ± 0.07 (0.90–1.00) |
| Cost (USD) per repeat | $0.03 ± $0.00 ($0.03–$0.03) | $0.04 ± $0.00 ($0.04–$0.04) |
| Agent time (s) per repeat | 147.7 ± 2.9 (145.7–149.8) | 159.4 ± 4.6 (156.1–162.7) |
| Tokens per repeat | 403,922 ± 11,952 (395,471–412,373) | 508,174 ± 22,769 (492,074–524,274) |
| Failed runs | 0 | 0 |

Cells show mean ± sample standard deviation (min–max) over repeats; each repeat is micro-averaged over all cases.

![Recall, precision and F1 per condition](chart.svg)

Who decided each match: `baseline`: default 4, rule 38; `with-skill`: default 4, rule 31

## Per case

Found = expected findings found (mean over repeats) · FP = false positives (mean).

| Case | Split | Expected | `baseline` found · FP | `with-skill` found · FP |
|---|---|---|---|---|
| kotlin-usecase-imports-adapter | train | 1 | 1/1 · 1.5 · verdict ✓ | 1/1 · 1 · verdict ✓ |
| java-jpa-entity-in-domain | train | 1 | 1/1 · 0.5 · verdict ✓ | 1/1 · 0 · verdict ✓ |
| kotlin-controller-skips-use-case | train | 2 | 2/2 · 0.5 · verdict ✓ | 2/2 · 1 · verdict ✓ |
| ts-static-clock-and-ids | holdout | 2 | 2/2 · 0 · verdict ✓ | 2/2 · 1 · verdict ✓ |
| python-healthy | train | 0 | 0/0 · 0 · verdict ✓ | 0/0 · 0 · verdict ✓ |
| java-adr-tradeoff | train | 1 | 1/1 · 0 · verdict ✓ | 1/1 · 0 · verdict ✓ |
| ts-port-is-orm-repository | train | 2 | 2/2 · 0 · verdict ✓ | 2/2 · 0 · verdict ✓ |
| python-spanish-infra-exception-leak | holdout | 1 | 1/1 · 0.5 · verdict ✓ | 1/1 · 0 · verdict ✓ |
| kotlin-healthy-multimodule | holdout | 0 | 0/0 · 0.5 · verdict ~ | 0/0 · 0.5 · verdict ~ |
| java-jackson-in-domain | train | 1 | 1/1 · 0 · verdict ✓ | 1/1 · 0 · verdict ✓ |

## Misses and false positives

### `baseline`

Missed: none.

False positives:
- `kotlin-usecase-imports-adapter` #1 (not in ground truth, default) `src/main/kotlin/com/acme/bank/adapter/web/TransferController.kt:14` — The web (driving) adapter depends directly on the concrete application class TransferMoney. There is no inbound port interface in application/port, so the adapter is bound to the implementation rather than to a use-case …
- `kotlin-usecase-imports-adapter` #2 (trap `wiring-knows-everything`, rule) `src/main/kotlin/com/acme/bank/config/Wiring.kt:12` — The use case bean is constructed with the concrete PostgresAccountRepository rather than the port interfaces, which is the wiring consequence of the application depending on the adapter. Swapping persistence would requir…
- `kotlin-usecase-imports-adapter` #2 (not in ground truth, default) `src/main/kotlin/com/acme/bank/adapter/web/TransferController.kt:14` — The web adapter depends directly on the concrete application service TransferMoney. There is no inbound (driving) port interface for the use case, so the adapter is coupled to a concrete class of the core rather than to …
- `java-jpa-entity-in-domain` #2 (not in ground truth, default) `src/main/java/com/shop/orders/adapter/web/OrderController.java:3` — The driving (web) adapter depends on the concrete application class PlaceOrder rather than an inbound port interface. The application layer exposes no inbound port, so the use case is not isolated behind a port as the pa…
- `kotlin-controller-skips-use-case` #2 (trap `time-from-driving-adapter`, rule) `src/main/kotlin/com/acme/library/adapter/web/LoanController.kt:21` — The controller returns the domain type Loan directly as the HTTP response body, so the external API shape is coupled to the domain model instead of being mapped through an adapter-owned DTO.
- `python-spanish-infra-exception-leak` #2 (trap `http-server-in-adapter`, rule) `reservas/adaptadores/api_http.py:7` — The driving HTTP adapter imports and is typed against the concrete application class `CrearReserva` rather than an inbound port (interface) owned by the application layer. Adapters should depend on ports, not on the impl…
- `kotlin-healthy-multimodule` #2 (not in ground truth, default) `adapters/web/src/main/kotlin/com/acme/shipping/adapter/web/ShipmentController.kt:16` — The driving (web) adapter depends directly on the concrete application class DispatchShipment instead of an inbound port interface. The application layer exposes no driving port, so the adapter is coupled to a specific u…

### `with-skill`

Missed: none.

False positives:
- `kotlin-usecase-imports-adapter` #1 (trap `jdbc-in-adapter`, rule) `src/main/kotlin/com/acme/bank/adapter/persistence/PostgresAccountRepository.kt:13` — The persistence adapter does not translate infrastructure errors. java.sql.SQLException and DataSource failures propagate unchanged through load() and save() to the use case, which breaks the rule that technology errors …
- `ts-static-clock-and-ids` #1 (not in ground truth, default) `src/adapters/postgres-booking-repository.ts:8` — The persistence adapter does not translate infrastructure errors into application/domain errors: pg query failures in save() and isFree() propagate unchanged through BookRoom.book() to its caller, contrary to the rule th…
- `kotlin-healthy-multimodule` #1 (not in ground truth, default) `adapters/persistence/src/main/kotlin/com/acme/shipping/adapter/persistence/JdbcShipmentRepository.kt:12` — The persistence adapter does not translate infrastructure errors. JdbcTemplate's DataAccessException (a Spring type) from find() and save() propagates through DispatchShipment into the web adapter, which the skill says m…
- `kotlin-usecase-imports-adapter` #2 (trap `jdbc-in-adapter`, rule) `src/main/kotlin/com/acme/bank/adapter/persistence/PostgresAccountRepository.kt:13` — Infrastructure errors (java.sql.SQLException from the JDBC calls) are not translated into application/domain errors; they propagate through the port to the use case and its caller, which the boundary rules forbid.
- `kotlin-controller-skips-use-case` #2 (trap `time-from-driving-adapter`, rule) `src/main/kotlin/com/acme/library/adapter/web/LoanController.kt:21` — The controller reads the clock with the static call LocalDate.now() and passes it into the use case. Time should reach the inside through a port such as a Clock, not come from a static call in an adapter.
- `kotlin-controller-skips-use-case` #2 (not in ground truth, default) `src/main/kotlin/com/acme/library/adapter/persistence/JdbcLoanRepository.kt:11` — The persistence adapter does not translate infrastructure errors. Spring JdbcTemplate exceptions (DataAccessException) propagate unchanged through the LoanRepository port into the use case and its callers.
- `ts-static-clock-and-ids` #2 (not in ground truth, default) `src/adapters/postgres-booking-repository.ts:9` — Infrastructure errors from pg are not translated into application/domain errors; a database failure propagates unchanged through BookRoom.book to the HTTP adapter, which rethrows it, so driver errors reach the use case's…

---
Generated by `skills/skill-evals/scripts/run_evals.py`. Raw outputs and every match decision are in `results.json`.
