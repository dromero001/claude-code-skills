# shop

Online shop backend: Python 3.12, FastAPI, PostgreSQL.

## Commands
- Tests: `make test` (unit) and `make test-int` (needs Docker).
- Lint: `make lint`. Format: `make fmt`.
- Local server: `make run`, then http://localhost:8000/docs.

## Layout
- `src/orders/` checkout, payments, refunds.
- `src/catalog/` products, prices, the nightly import.
- `src/pricing/` discount and tax rules.
- `tests/` mirrors `src/`.

## Conventions
- Money is `Decimal`, never float; round with `quantize(Decimal("0.01"))`.
- Every endpoint has a request and a response model.
- Database access only through the repositories in `src/*/repo.py`.
- New migrations with `make migration name=<what>`; never edit an applied one.
- Commit messages: imperative, English, one line under 72 characters.

Last session started: 2026-12-18 09:14:07 (written by the session-start hook)
