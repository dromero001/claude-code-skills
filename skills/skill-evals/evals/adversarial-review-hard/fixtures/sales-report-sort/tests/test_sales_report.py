import sqlite3
import unittest

from reports.params import BadRequest
from reports.routes import sales_list


def db():
    conn = sqlite3.connect(":memory:")
    conn.execute("create table sales (id integer primary key, created_at text, customer_name text, total_cents int)")
    conn.executemany("insert into sales values (?, ?, ?, ?)",
                     [(1, "2026-12-01", "Bea", 500), (2, "2026-12-02", "Ana", 900), (3, "2026-12-03", "Ana", 100)])
    return conn


class SalesListTest(unittest.TestCase):
    def test_sorts_by_total_descending(self):
        ids = [s["id"] for s in sales_list(db(), {"sort": "total", "order": "desc"})["sales"]]
        self.assertEqual([2, 1, 3], ids)

    def test_ties_are_broken_by_id(self):
        ids = [s["id"] for s in sales_list(db(), {"sort": "customer"})["sales"]]
        self.assertEqual([2, 3, 1], ids)

    def test_pages(self):
        ids = [s["id"] for s in sales_list(db(), {"limit": "2", "offset": "2"})["sales"]]
        self.assertEqual([3], ids)

    def test_rejects_unknown_sort_and_bad_limits(self):
        for params in ({"sort": "id; drop table sales"}, {"limit": "0"}, {"limit": "500"}, {"offset": "-1"},
                       {"limit": "x"}):
            with self.subTest(params=params), self.assertRaises(BadRequest):
                sales_list(db(), params)
