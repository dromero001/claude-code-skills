from __future__ import annotations

import sqlite3
from dataclasses import dataclass


class UnknownCustomer(LookupError):
    pass


@dataclass(frozen=True)
class Customer:
    id: int
    name: str
    email: str

    def __post_init__(self) -> None:
        if not self.email or "@" not in self.email:
            raise ValueError(f"customer {self.id} needs a valid email")


class Customers:
    def __init__(self, db: sqlite3.Connection) -> None:
        self._db = db

    def get(self, customer_id: int) -> Customer:
        """The customer with that id. Never returns None: raises UnknownCustomer instead."""
        row = self._db.execute("select id, name, email from customers where id = ?", (customer_id,)).fetchone()
        if row is None:
            raise UnknownCustomer(customer_id)
        return Customer(*row)
