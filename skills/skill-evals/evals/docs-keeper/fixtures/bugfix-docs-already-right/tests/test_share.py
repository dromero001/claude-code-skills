import unittest
from decimal import Decimal

from splitbill import share


class ShareTest(unittest.TestCase):
    def test_shares_add_up_to_the_bill(self):
        self.assertEqual(sum(share(100, 3)), Decimal("100"))

    def test_half_a_cent_rounds_up(self):
        # 0.25 / 2 = 0.125 -> 0.13 (half up), not 0.12 (Python's round() rounds half to even)
        self.assertEqual(share(Decimal("0.25"), 2)[1], Decimal("0.13"))
