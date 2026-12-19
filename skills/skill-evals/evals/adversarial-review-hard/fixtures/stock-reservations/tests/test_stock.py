import sqlite3
import unittest
from pathlib import Path

from inventory.stock import OutOfStock, Stock, UnknownProduct

SCHEMA = (Path(__file__).parent.parent / "inventory" / "schema.sql").read_text()


def db():
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA)
    conn.executemany("insert into products values (?, ?, ?)", [(1, "mug", 5), (2, "plate", 0)])
    conn.commit()
    return conn


class AvailableTest(unittest.TestCase):
    def test_available(self):
        self.assertEqual(5, Stock(db()).available(1))

    def test_unknown(self):
        with self.assertRaises(UnknownProduct):
            Stock(db()).available(99)


class ReserveTest(unittest.TestCase):
    def test_reserve_decrements(self):
        stock = Stock(db())
        stock.reserve(1, 2)
        self.assertEqual(3, stock.available(1))

    def test_cannot_go_below_zero_and_changes_nothing(self):
        stock = Stock(db())
        with self.assertRaises(OutOfStock):
            stock.reserve(1, 6)
        self.assertEqual(5, stock.available(1))

    def test_rejects_non_positive_quantities(self):
        for q in (0, -1, 1.5, True):
            with self.subTest(q=q), self.assertRaises(ValueError):
                Stock(db()).reserve(1, q)

    def test_unknown_product(self):
        with self.assertRaises(UnknownProduct):
            Stock(db()).reserve(99, 1)


class ReleaseTest(unittest.TestCase):
    def test_release_after_reserve_on_product_one(self):
        stock = Stock(db())
        stock.reserve(1, 1)
        stock.release(1, 1)
        self.assertEqual(5, stock.available(1))
