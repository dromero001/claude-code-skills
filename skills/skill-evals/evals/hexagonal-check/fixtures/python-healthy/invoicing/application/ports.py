from __future__ import annotations

from datetime import date
from typing import Protocol

from invoicing.domain.invoice import Invoice


class InvoiceRepository(Protocol):
    def add(self, invoice: Invoice) -> None: ...


class Calendar(Protocol):
    def today(self) -> date: ...


class InvoiceNumbers(Protocol):
    def next_number(self) -> str: ...
