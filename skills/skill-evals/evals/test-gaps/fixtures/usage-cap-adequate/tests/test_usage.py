import unittest

from billing.usage import usage_charge


class UsageChargeTest(unittest.TestCase):
    def test_usage_below_the_cap_is_charged_per_mb(self):
        self.assertEqual(usage_charge(150, 1000), 3.00)

    def test_usage_at_the_cap_is_charged_in_full(self):
        self.assertEqual(usage_charge(1000, 1000), 20.00)

    def test_usage_above_the_cap_is_charged_as_the_cap(self):
        self.assertEqual(usage_charge(1001, 1000), 20.00)
        self.assertEqual(usage_charge(5000, 1000), 20.00)

    def test_no_usage_costs_nothing(self):
        self.assertEqual(usage_charge(0, 1000), 0.00)

    def test_the_charge_is_rounded_to_the_cent(self):
        self.assertEqual(usage_charge(12.345, 1000), 0.25)

    def test_negative_usage_is_rejected(self):
        with self.assertRaises(ValueError):
            usage_charge(-1, 1000)
