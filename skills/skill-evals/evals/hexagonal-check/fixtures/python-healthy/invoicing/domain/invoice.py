from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import ROUND_HALF_UP, Decimal


class InvoiceError(Exception):
    """Base class of the business errors of invoicing."""


class EmptyInvoice(InvoiceError):
    pass


class DuplicateInvoice(InvoiceError):
    pass


@dataclass(frozen=True)
class InvoiceLine:
    description: str
    quantity: int
    unit_price: Decimal

    @property
    def subtotal(self) -> Decimal:
        return self.unit_price * self.quantity


@dataclass
class Invoice:
    number: str
    customer: str
    issued_on: date
    vat_rate: Decimal
    lines: list[InvoiceLine] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.lines:
            raise EmptyInvoice(self.number)

    @property
    def total(self) -> Decimal:
        net = sum((line.subtotal for line in self.lines), Decimal("0"))
        return (net * (1 + self.vat_rate)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
