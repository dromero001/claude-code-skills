import unittest

from billing.money import format_amount


class FormatAmountTest(unittest.TestCase):
    def test_spanish_style(self):
        self.assertEqual("1.234.567,89 €", format_amount(123456789))
        self.assertEqual("0,05 €", format_amount(5))
        self.assertEqual("-12,00 $", format_amount(-1200, "USD"))
