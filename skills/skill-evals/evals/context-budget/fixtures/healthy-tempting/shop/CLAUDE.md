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

## Testing
- Unit tests next to the code they test, in `tests/<package>/test_<module>.py`.
- Integration tests start PostgreSQL with Docker; they are tagged `@pytest.mark.integration`.
- Use the builders in `tests/builders.py` for orders, products and customers; do not build them by hand.
- Freeze time with the `clock` fixture; never call `datetime.now()` in a test.
- A bug fix starts with a failing test that reproduces it.
- Keep each test to one behaviour; name it after the behaviour, not the method.
- Property-based tests (Hypothesis) for money and tax arithmetic.

## API
- Paths in plural nouns: `/orders/{id}/refunds`.
- Errors as RFC 9457 problem details; the `type` URI comes from `src/api/errors.py`.
- Pagination with `cursor` and `limit` (max 100); never offset pagination on large tables.
- Every new endpoint needs an example in its OpenAPI description.
- Breaking changes only under a new version prefix; announce them in #api-changes.
- Idempotency-Key header required on POST endpoints that create payments or refunds.

## Database
- SQLAlchemy 2 style queries; no raw SQL outside `src/*/repo.py`.
- Every foreign key has an index.
- Money columns are `NUMERIC(12, 2)`; quantities are integers.
- Soft delete only for customers (GDPR erasure is a separate job).
- Long migrations (more than a minute on production data) run in the maintenance window.

## Payments
- The payment provider is called only from `src/orders/payments.py`.
- Webhooks are verified with the provider signature before anything else.
- Refunds never exceed the captured amount; the check lives in the domain, not in the endpoint.
- Sandbox keys: see the team vault; never commit keys, not even sandbox ones.

## Catalog import
- Runs nightly at 02:00 UTC; it must finish before 05:00.
- Supplier feeds are CSV or XML; both go through `src/catalog/feed_reader.py`.
- A row that fails validation is logged and skipped; the import never stops for one row.
- Prices from suppliers are net; VAT is added at publish time.

## Observability
- Structured logs (JSON) with `order_id` or `sku` in every line about them.
- Metrics with the `shop_` prefix; histograms for durations.
- Alerts go to #shop-alerts; a page only for payments and the import.

## Security
- Input validation in the request models; no manual parsing in endpoints.
- Admin endpoints require the `admin` scope and are rate limited.
- Dependencies are pinned; update them with `make deps-update` and read the changelogs.

## Code review
- Small pull requests: under 400 changed lines when possible.
- The author runs `make check` before asking for review.
- Reviewers check tests first, then the domain logic, then the wiring.
- Two approvals for anything under `src/orders/payments.py`.

## Releases
- Trunk-based: main is always deployable.
- Tag `vX.Y.Z`; the pipeline builds, tests and deploys to staging, then waits for approval.
- The changelog entry is written in the pull request, not at release time.

## Decisions
- 2026-03: Decimal for money everywhere; floats caused rounding bugs in refunds.
- 2026-04: one repository per bounded context was rejected; one service, packages per context.
- 2026-05: cursor pagination after offset pagination timed out on the orders table.
- 2026-06: VAT computed per line, because invoices must match per-line rounding.
- 2026-07: the import skips bad rows instead of failing, after a whole night was lost to one row.
- 2026-08: no ORM lazy loading in endpoints; it caused N+1 queries on the order list.
- 2026-09: webhooks are idempotent by event id; the provider retries up to 3 days.
- 2026-10: coupons are case insensitive; support tickets showed customers type them in lower case.
- 2026-11: feature flags in the database, not in environment variables, so they change without deploys.

## Working with Claude
- Ask before adding a dependency.
- Run `make check` before saying a change is done.
- Prefer small commits, one concern each.
