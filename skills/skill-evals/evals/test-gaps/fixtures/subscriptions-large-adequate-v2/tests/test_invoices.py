import unittest
from datetime import date
from unittest.mock import patch

from billing.coupons import Coupon, discount
from billing.invoice import OPEN, Invoice, Line, build_invoice
from billing.statement import render
from tests.helpers import subscription

TODAY = date(2026, 4, 10)


class CouponTest(unittest.TestCase):
    def test_the_last_day_counts(self):
        spring = Coupon("SPRING", 20, valid_until=date(2026, 4, 30))
        self.assertEqual(discount(spring, 1000, date(2026, 4, 29), 1), 200)
        self.assertEqual(discount(spring, 1000, date(2026, 4, 30), 5), 200)
        self.assertEqual(discount(spring, 1000, date(2026, 5, 1), 1), 0)

    def test_only_on_the_first_invoice(self):
        welcome = Coupon("WELCOME", 50, valid_until=date(2026, 12, 31), first_invoice_only=True)
        self.assertEqual(discount(welcome, 1000, TODAY, 1), 500)
        self.assertEqual(discount(welcome, 1000, TODAY, 2), 0)

    def test_no_coupon(self):
        self.assertEqual(discount(None, 1000, TODAY, 1), 0)


class InvoiceTest(unittest.TestCase):
    def test_an_empty_one_is_worth_nothing(self):
        self.assertEqual(Invoice("S1-1", "Ada").total, 0)

    @patch("billing.invoice.tax_for", return_value=189)
    def test_plan_only(self, tax_for):
        invoice = build_invoice(subscription(), used=100, today=TODAY)
        self.assertEqual(invoice.number, "S1-1")
        self.assertEqual(invoice.customer, "Ada")
        self.assertEqual(invoice.status, OPEN)
        self.assertEqual(invoice.lines, [Line("Basic, one month", 900)])
        self.assertEqual((invoice.subtotal, invoice.discount, invoice.tax, invoice.total), (900, 0, 189, 1089))
        tax_for.assert_called_once_with(900, "ES", False)

    def test_a_year_with_the_real_vat(self):
        invoice = build_invoice(subscription(period="year"), used=0, today=TODAY)
        self.assertEqual(invoice.lines, [Line("Basic, one year", 9000)])
        self.assertEqual((invoice.tax, invoice.total), (1890, 10890))

    @patch("billing.invoice.tax_for", return_value=300)
    def test_extra_units_discount_and_vat(self, tax_for):
        coupon = Coupon("TEN", 10, valid_until=TODAY)
        sold = subscription(country="FR", business=True, invoices=3)
        invoice = build_invoice(sold, used=101, today=TODAY, coupon=coupon)
        self.assertEqual(invoice.number, "S1-4")
        self.assertEqual(invoice.lines, [Line("Basic, one month", 900), Line("1 extra units", 5)])
        self.assertEqual((invoice.subtotal, invoice.discount, invoice.tax, invoice.total), (905, 91, 300, 1114))
        tax_for.assert_called_once_with(814, "FR", True)

    @patch("billing.invoice.tax_for", return_value=0)
    def test_an_expired_coupon_takes_nothing_off(self, _):
        coupon = Coupon("OLD", 50, valid_until=date(2026, 4, 9))
        self.assertEqual(build_invoice(subscription(), 0, TODAY, coupon).discount, 0)

    @patch("billing.invoice.tax_for", return_value=0)
    def test_a_first_invoice_coupon_does_not_work_on_the_second(self, _):
        coupon = Coupon("WELCOME", 50, valid_until=TODAY, first_invoice_only=True)
        self.assertEqual(build_invoice(subscription(invoices=0), 0, TODAY, coupon).discount, 450)
        self.assertEqual(build_invoice(subscription(invoices=1), 0, TODAY, coupon).discount, 0)


class StatementTest(unittest.TestCase):
    def test_with_a_discount(self):
        invoice = Invoice("S1-1", "Ada", [Line("Basic, one month", 900), Line("2 extra units", 10)], discount=91, tax=172)
        self.assertEqual(render(invoice), "Invoice S1-1 for Ada\nBasic, one month: 9.00 EUR\n2 extra units: 0.10 EUR\n"
                                          "Discount: -0.91 EUR\nVAT: 1.72 EUR\nTotal: 9.91 EUR")

    def test_without_a_discount(self):
        invoice = Invoice("S1-1", "Ada", [Line("Basic, one month", 900)], tax=189)
        self.assertEqual(render(invoice), "Invoice S1-1 for Ada\nBasic, one month: 9.00 EUR\nVAT: 1.89 EUR\nTotal: 10.89 EUR")
