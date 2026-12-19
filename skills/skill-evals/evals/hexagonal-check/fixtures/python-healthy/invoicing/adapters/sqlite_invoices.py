from __future__ import annotations

import sqlite3

from invoicing.domain.invoice import DuplicateInvoice, Invoice


class SqliteInvoices:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self._db = connection

    def add(self, invoice: Invoice) -> None:
        try:
            with self._db:
                self._db.execute(
                    "insert into invoices (number, customer, issued_on, total) values (?, ?, ?, ?)",
                    (invoice.number, invoice.customer, invoice.issued_on.isoformat(), str(invoice.total)),
                )
        except sqlite3.IntegrityError as e:
            raise DuplicateInvoice(invoice.number) from e


class SqliteInvoiceNumbers:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self._db = connection

    def next_number(self) -> str:
        with self._db:
            (n,) = self._db.execute("update counters set value = value + 1 where name = 'invoice' returning value").fetchone()
        return f"INV-{n:06d}"
