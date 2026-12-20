import unittest
from datetime import date

from orders.refunds import can_refund


class RefundTest(unittest.TestCase):
    def test_paid_recently_can_be_refunded(self):
        self.assertTrue(can_refund(True, date(2026, 3, 1), date(2026, 3, 11)))

    def test_unpaid_and_old_cannot(self):
        self.assertFalse(can_refund(False, date(2026, 1, 1), date(2026, 3, 1)))
