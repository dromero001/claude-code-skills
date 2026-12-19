import sqlite3
import unittest

from bank.model import TransferRequest
from bank.transfers import FEE_ACCOUNT, InsufficientFunds, Transfers


def bank(**balances):
    db = sqlite3.connect(":memory:")
    db.execute("create table accounts (id text primary key, balance int not null)")
    for account, cents in {**balances, FEE_ACCOUNT: 0}.items():
        db.execute("insert into accounts values (?, ?)", (account, cents))
    db.commit()
    return db


def balances(db):
    return dict(db.execute("select id, balance from accounts"))


class TransfersTest(unittest.TestCase):
    def test_sender_pays_amount_plus_fee(self):
        db = bank(A=20000, B=0)
        self.assertEqual(150, Transfers(db).execute(TransferRequest("A", "B", 10000)))
        self.assertEqual({"A": 9850, "B": 10000, FEE_ACCOUNT: 150}, balances(db))

    def test_insufficient_funds_changes_nothing(self):
        db = bank(A=10100, B=0)
        with self.assertRaises(InsufficientFunds):
            Transfers(db).execute(TransferRequest("A", "B", 10000))
        self.assertEqual({"A": 10100, "B": 0, FEE_ACCOUNT: 0}, balances(db))

    def test_invalid_requests_are_refused(self):
        for args in [("A", "B", 0), ("A", "B", -5), ("A", "A", 100)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                TransferRequest(*args)


if __name__ == "__main__":
    unittest.main()
