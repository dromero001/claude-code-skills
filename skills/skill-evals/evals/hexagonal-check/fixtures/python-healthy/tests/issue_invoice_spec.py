import unittest
from datetime import date
from decimal import Decimal

from invoicing.application.issue_invoice import IssueInvoice
from invoicing.domain.invoice import EmptyInvoice, InvoiceLine


class InMemoryInvoices:
    def __init__(self):
        self.saved = []

    def add(self, invoice):
        self.saved.append(invoice)


class FixedCalendar:
    def today(self):
        return date(2026, 3, 1)


class Counter:
    def __init__(self):
        self.n = 0

    def next_number(self):
        self.n += 1
        return f"T-{self.n}"


class IssueInvoiceSpec(unittest.TestCase):
    def setUp(self):
        self.invoices = InMemoryInvoices()
        self.issue = IssueInvoice(self.invoices, FixedCalendar(), Counter(), Decimal("0.21"))

    def test_issues_an_invoice_with_vat_on_the_given_day(self):
        invoice = self.issue.issue("ACME", [InvoiceLine("bolts", 10, Decimal("1.50"))])
        self.assertEqual(Decimal("18.15"), invoice.total)
        self.assertEqual(date(2026, 3, 1), invoice.issued_on)
        self.assertEqual([invoice], self.invoices.saved)

    def test_refuses_an_invoice_without_lines(self):
        with self.assertRaises(EmptyInvoice):
            self.issue.issue("ACME", [])
