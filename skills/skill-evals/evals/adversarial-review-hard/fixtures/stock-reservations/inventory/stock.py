from __future__ import annotations

import sqlite3


class OutOfStock(Exception):
    pass


class UnknownProduct(Exception):
    pass


def _positive(quantity: int) -> int:
    if not isinstance(quantity, int) or isinstance(quantity, bool) or quantity <= 0:
        raise ValueError(f"quantity must be a positive integer, got {quantity!r}")
    return quantity


class Stock:
    def __init__(self, db: sqlite3.Connection) -> None:
        self._db = db

    def _update(self, sql: str, params: tuple) -> int:
        """Runs one UPDATE in its own transaction; a CHECK violation (stock < 0) becomes OutOfStock."""
        try:
            with self._db:
                return self._db.execute(sql, params).rowcount
        except sqlite3.IntegrityError as exc:
            if "CHECK constraint failed" in str(exc):
                raise OutOfStock() from exc
            raise

    def available(self, product_id: int) -> int:
        row = self._db.execute("select stock from products where id = ?", (product_id,)).fetchone()
        if row is None:
            raise UnknownProduct(product_id)
        return row[0]

    def reserve(self, product_id: int, quantity: int) -> None:
        changed = self._update("update products set stock = stock - ? where id = ?",
                               (_positive(quantity), product_id))
        if changed == 0:
            raise UnknownProduct(product_id)

    def release(self, product_id: int, quantity: int) -> None:
        changed = self._update("update products set stock = stock + ? where id = ?",
                               (product_id, _positive(quantity)))
        if changed == 0:
            raise UnknownProduct(product_id)
