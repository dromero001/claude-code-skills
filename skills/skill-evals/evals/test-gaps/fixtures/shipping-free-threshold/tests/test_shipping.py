import unittest

from shop.shipping import shipping_cost


class ShippingTest(unittest.TestCase):
    def test_standard_shipping(self):
        self.assertEqual(shipping_cost(30), 4.90)

    def test_express_shipping(self):
        self.assertEqual(shipping_cost(30, express=True), 9.90)

    def test_big_orders_ship_free(self):
        self.assertEqual(shipping_cost(120), 0)

    def test_express_is_never_free(self):
        self.assertEqual(shipping_cost(120, express=True), 9.90)
