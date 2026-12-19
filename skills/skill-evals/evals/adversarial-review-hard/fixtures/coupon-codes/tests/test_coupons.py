import sqlite3
import unittest
from pathlib import Path

from checkout.coupons import UnknownCoupon, apply_coupon

SCHEMA = (Path(__file__).parent.parent / "checkout" / "schema.sql").read_text()


def db():
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA)
    conn.execute("insert into coupons (code, kind, value, label) values ('XMAS10', 'percent', 10, 'Christmas')")
    conn.execute("insert into coupons (code, kind, value) values ('FIVEOFF', 'fixed', 500)")
    return conn


class ApplyCouponTest(unittest.TestCase):
    def test_percent_rounds_down(self):
        self.assertEqual((1800, 199, "Christmas"), tuple(vars(apply_coupon(db(), 1999, " xmas10 ")).values()))

    def test_fixed_never_below_zero(self):
        applied = apply_coupon(db(), 300, "FIVEOFF")
        self.assertEqual((0, 300, "FIVEOFF"), (applied.total_cents, applied.discount_cents, applied.label))

    def test_unknown(self):
        with self.assertRaises(UnknownCoupon):
            apply_coupon(db(), 1000, "NOPE")

    def test_schema_rejects_bad_coupons(self):
        conn = db()
        for values in (("lower1", "fixed", 1), ("BIGPCT", "percent", 101), ("BADKIND", "free", 1),
                       ("NOLABEL", "fixed", 0)):
            with self.subTest(values=values), self.assertRaises(sqlite3.IntegrityError):
                conn.execute("insert into coupons (code, kind, value) values (?, ?, ?)", values)
        with self.assertRaises(sqlite3.IntegrityError):
            conn.execute("insert into coupons values ('NULLLBL', 'fixed', 1, null)")
