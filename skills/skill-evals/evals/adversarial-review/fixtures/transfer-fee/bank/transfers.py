from __future__ import annotations

import sqlite3

from bank.fees import transfer_fee
from bank.model import TransferRequest

FEE_ACCOUNT = "BANK-FEES"


class InsufficientFunds(Exception):
    pass


class Transfers:
    def __init__(self, db: sqlite3.Connection) -> None:
        self._db = db

    def execute(self, request: TransferRequest) -> int:
        """Moves the money and returns the fee charged."""
        fee = transfer_fee(request.amount_cents)
        debit = request.amount_cents + fee
        with self._db:  # one transaction: commits at the end, rolls back on any exception
            cur = self._db.execute(
                "update accounts set balance = balance - ? where id = ? and balance >= ?",
                (debit, request.source, debit),
            )
            if cur.rowcount != 1:
                raise InsufficientFunds(request.source)
            self._db.execute("update accounts set balance = balance + ? where id = ?",
                             (request.amount_cents, request.target))
            self._db.execute("update accounts set balance = balance + ? where id = ?", (fee, FEE_ACCOUNT))
        return fee
