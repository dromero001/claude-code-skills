"""Parsing of query parameters. Every value that reaches SQL text (not a bound parameter) is checked here
against a fixed allowlist; the repository trusts what this module returns."""

from __future__ import annotations

from dataclasses import dataclass

SORT_COLUMNS = {"date": "created_at", "total": "total_cents", "customer": "customer_name"}


class BadRequest(ValueError):
    pass


@dataclass(frozen=True)
class Listing:
    column: str        # always a value of SORT_COLUMNS
    descending: bool
    limit: int         # 1..200
    offset: int        # >= 0


def parse_listing(params: dict[str, str]) -> Listing:
    sort = params.get("sort", "date")
    if sort not in SORT_COLUMNS:
        raise BadRequest(f"unknown sort {sort!r}")
    try:
        limit = int(params.get("limit", "50"))
        offset = int(params.get("offset", "0"))
    except ValueError:
        raise BadRequest("limit and offset must be integers") from None
    if not 1 <= limit <= 200 or offset < 0:
        raise BadRequest("limit must be 1..200 and offset >= 0")
    return Listing(SORT_COLUMNS[sort], params.get("order") == "desc", limit, offset)
