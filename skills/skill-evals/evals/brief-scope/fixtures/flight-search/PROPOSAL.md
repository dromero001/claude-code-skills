# Proposal
1. `GET /flights?origin&destination` returns the merged results of the three suppliers, sorted by price.
2. A `cursor` parameter and a `nextCursor` field for pagination.
3. Supplier responses stored in PostgreSQL.
4. If a supplier fails, the results of the other two are returned.
5. Structured log line and latency metric per supplier call.
6. Grafana board with panels for latency, errors, cache, JVM, database pool and business KPIs.
7. `GET /flights/export` downloads the results as CSV.
