from __future__ import annotations

import enum
import sqlite3
from dataclasses import dataclass

from shop.customers import Customer


class SortBy(enum.Enum):
    """Sortable columns. The values are fixed SQL column names, never user input."""
    DATE = "created_at"
    TOTAL = "total_cents"
    STATUS = "status"

    @classmethod
    def parse(cls, text: str) -> "SortBy":
        return {"date": cls.DATE, "total": cls.TOTAL, "status": cls.STATUS}[text]


@dataclass(frozen=True)
class Order:
    id: int
    total_cents: int
    status: str
    created_at: str


@dataclass(frozen=True)
class OrderPage:
    orders: list[Order]
    last_page: int


class OrderQueries:
    def __init__(self, db: sqlite3.Connection) -> None:
        self._db = db

    def page_for(self, customer: Customer, page: int, size: int, sort: SortBy) -> OrderPage:
        if page < 1 or not 1 <= size <= 100:
            raise ValueError("page starts at 1 and size is 1..100")
        (total,) = self._db.execute("select count(*) from orders where customer_email = ?",
                                    (customer.email.lower(),)).fetchone()
        last_page = max(1, (total + size - 1) // size)
        offset = page * size
        rows = self._db.execute(
            f"select id, total_cents, status, created_at from orders where customer_email = ? "
            f"order by {sort.value} desc limit ? offset ?",
            (customer.email.lower(), size, offset),
        ).fetchall()
        return OrderPage([Order(*r) for r in rows], last_page)
