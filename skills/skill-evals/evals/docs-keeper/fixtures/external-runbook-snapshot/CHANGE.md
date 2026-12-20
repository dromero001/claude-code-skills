# Change: move the health check to /healthz

The platform team's new load balancer template probes `/healthz`, like every other service. The
payments service now answers its health check on `GET /healthz`; `/health` returns 404 from this
release on.

Files: `payments/app.py`.
