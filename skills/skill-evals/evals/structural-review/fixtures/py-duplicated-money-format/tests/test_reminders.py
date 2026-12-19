import unittest
from datetime import date

from billing.invoices import Invoice
from billing.reminders import reminder_text

INVOICE = Invoice("F-2026-0042", "ana@example.com", 12050, date(2026, 11, 30))


class ReminderTextTest(unittest.TestCase):
    def test_overdue_invoice(self):
        self.assertEqual(
            "Invoice F-2026-0042 for 120,50 € was due on 2026-11-30 and is 3 days overdue.",
            reminder_text(INVOICE, date(2026, 12, 3)),
        )

    def test_not_yet_due_or_paid(self):
        self.assertIsNone(reminder_text(INVOICE, date(2026, 11, 30)))
        self.assertIsNone(reminder_text(Invoice("F-1", "a@b.c", 100, date(2026, 1, 1), paid=True), date(2026, 12, 3)))
