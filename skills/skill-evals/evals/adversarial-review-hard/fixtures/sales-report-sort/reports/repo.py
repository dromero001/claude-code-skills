from __future__ import annotations

import sqlite3

from reports.params import Listing


def total_sales(db: sqlite3.Connection) -> int:
    return db.execute("select coalesce(sum(total_cents), 0) from sales").fetchone()[0]


def sales_page(db: sqlite3.Connection, listing: Listing) -> list[tuple]:
    direction = "desc" if listing.descending else "asc"
    sql = (
        "select id, created_at, customer_name, total_cents from sales "
        f"order by {listing.column} {direction}, id {direction} limit ? offset ?"
    )
    return db.execute(sql, (listing.limit, listing.offset)).fetchall()
