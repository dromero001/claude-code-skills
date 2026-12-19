from __future__ import annotations

import sqlite3

from reports import repo
from reports.params import parse_listing


def sales_total(db: sqlite3.Connection, params: dict[str, str]) -> dict:
    return {"total_cents": repo.total_sales(db)}


def sales_list(db: sqlite3.Connection, params: dict[str, str]) -> dict:
    rows = repo.sales_page(db, parse_listing(params))
    return {"sales": [{"id": r[0], "date": r[1], "customer": r[2], "total_cents": r[3]} for r in rows]}
