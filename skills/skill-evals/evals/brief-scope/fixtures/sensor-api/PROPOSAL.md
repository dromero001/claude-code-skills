# Proposal
1. `POST /readings` with sensor, time and Celsius value.
2. API key per sensor, checked on every `POST`.
3. `GET /sensors/{id}/readings?from&to`.
4. Nightly deletion of readings older than 13 months.
5. WebSocket channel that pushes each reading live.
6. A trend endpoint that estimates tomorrow's temperature.
7. An index on (sensor, time) so the range query is fast.
