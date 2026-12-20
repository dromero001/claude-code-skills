import unittest
from unittest.mock import Mock

from orders.cancel import CannotCancel, cancel_order
from orders.model import Order


class CancelTest(unittest.TestCase):
    def test_the_order_is_cancelled(self):
        order = Order("o1", "new", paid=False, amount=10.0)
        cancel_order(order, Mock(), Mock())
        self.assertEqual(order.status, "cancelled")

    def test_a_paid_order_is_refunded(self):
        payments = Mock()
        cancel_order(Order("o2", "new", paid=True, amount=25.0), payments, Mock())
        payments.refund.assert_called_once_with("o2", 25.0)

    def test_an_unpaid_order_is_not_refunded(self):
        payments = Mock()
        cancel_order(Order("o3", "new", paid=False, amount=25.0), payments, Mock())
        payments.refund.assert_not_called()

    def test_a_shipped_order_cannot_be_cancelled(self):
        with self.assertRaises(CannotCancel):
            cancel_order(Order("o4", "shipped", paid=True, amount=5.0), Mock(), Mock())
