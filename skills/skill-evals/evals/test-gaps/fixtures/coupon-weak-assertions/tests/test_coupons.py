import unittest

from shop.coupons import apply_coupon


class CouponTest(unittest.TestCase):
    def test_save10_gives_a_total(self):
        result = apply_coupon(80.0, "SAVE10")
        self.assertIsNotNone(result)

    def test_save10_lowers_the_total(self):
        self.assertTrue(apply_coupon(80.0, "SAVE10") < 80.0)

    def test_unknown_code_changes_nothing(self):
        self.assertEqual(apply_coupon(80.0, "BOGUS"), 80.0)
