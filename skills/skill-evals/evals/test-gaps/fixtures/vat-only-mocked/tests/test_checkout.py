import unittest
from unittest.mock import patch

from shop.checkout import place_order


class CheckoutTest(unittest.TestCase):
    @patch("shop.checkout.order_total", return_value=121.0)
    def test_the_order_carries_the_total_with_vat(self, _total):
        order = place_order("ana", [{"price": 50.0, "quantity": 2}])
        self.assertEqual(order["total"], 121.0)

    def test_an_order_needs_items(self):
        with self.assertRaises(ValueError):
            place_order("ana", [])
