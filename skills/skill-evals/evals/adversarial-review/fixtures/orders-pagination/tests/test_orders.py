import sqlite3
import unittest

from shop.api import list_orders
from shop.customers import Customers
from shop.orders import OrderQueries


def database(orders: int) -> sqlite3.Connection:
    db = sqlite3.connect(":memory:")
    db.execute("create table customers (id integer primary key, name text, email text)")
    db.execute("create table orders (id integer primary key, customer_email text, total_cents int, status text, created_at text)")
    db.execute("insert into customers values (1, 'Ana', 'Ana@Example.com')")
    for i in range(orders):
        db.execute("insert into orders (customer_email, total_cents, status, created_at) values (?, ?, ?, ?)",
                   ("ana@example.com", 100 * i, "paid", f"2026-01-{i + 1:02d}"))
    return db


class ListOrdersTest(unittest.TestCase):
    def call(self, db, **params):
        return list_orders(Customers(db), OrderQueries(db), 1, params)

    def test_last_page_rounds_up(self):
        for orders, size, last in [(0, 20, 1), (20, 20, 1), (21, 20, 2), (45, 20, 3)]:
            with self.subTest(orders=orders, size=size):
                status, body = self.call(database(orders), size=str(size))
                self.assertEqual((200, last), (status, body["last_page"]))

    def test_unknown_customer_is_404(self):
        db = database(1)
        self.assertEqual(404, list_orders(Customers(db), OrderQueries(db), 99, {})[0])

    def test_invalid_sort_or_size_is_400(self):
        db = database(1)
        self.assertEqual(400, self.call(db, sort="id; drop table orders")[0])
        self.assertEqual(400, self.call(db, size="101")[0])
        self.assertEqual(400, self.call(db, page="0")[0])


if __name__ == "__main__":
    unittest.main()
