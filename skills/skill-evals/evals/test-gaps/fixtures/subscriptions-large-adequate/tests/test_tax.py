import unittest

from billing.tax import UnknownCountry, tax_for


class TaxTest(unittest.TestCase):
    def test_each_country_has_its_rate(self):
        self.assertEqual([tax_for(1000, country, False) for country in ("ES", "FR", "DE", "PT")], [210, 200, 190, 230])

    def test_a_business_of_another_country_pays_none(self):
        self.assertEqual(tax_for(1000, "FR", True), 0)
        self.assertEqual(tax_for(1000, "ES", True), 210)

    def test_we_do_not_sell_to_other_countries(self):
        for business in (False, True):
            with self.assertRaises(UnknownCountry):
                tax_for(1000, "US", business)
