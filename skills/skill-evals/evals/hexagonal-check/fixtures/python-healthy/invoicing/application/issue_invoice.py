from __future__ import annotations

from decimal import Decimal

from invoicing.application.ports import Calendar, InvoiceNumbers, InvoiceRepository
from invoicing.domain.invoice import Invoice, InvoiceLine


class IssueInvoice:
    def __init__(self, invoices: InvoiceRepository, calendar: Calendar, numbers: InvoiceNumbers,
                 vat_rate: Decimal) -> None:
        self._invoices = invoices
        self._calendar = calendar
        self._numbers = numbers
        self._vat_rate = vat_rate

    def issue(self, customer: str, lines: list[InvoiceLine]) -> Invoice:
        invoice = Invoice(self._numbers.next_number(), customer, self._calendar.today(), self._vat_rate, lines)
        self._invoices.add(invoice)
        return invoice
