from dataclasses import dataclass, field

from billing.coupons import discount
from billing.plans import find_plan, price
from billing.tax import tax_for
from billing.usage import extra_cost, extra_units

OPEN = "OPEN"
PAID = "PAID"
UNPAID = "UNPAID"
PENDING = "PENDING"


@dataclass(frozen=True)
class Line:
    text: str
    cents: int


@dataclass
class Invoice:
    number: str
    customer: str
    lines: list = field(default_factory=list)
    discount: int = 0
    tax: int = 0
    status: str = OPEN

    @property
    def subtotal(self):
        return sum(line.cents for line in self.lines)

    @property
    def total(self):
        return self.subtotal - self.discount + self.tax


def build_invoice(subscription, used, today, coupon=None):
    plan = find_plan(subscription.plan_code)
    position = subscription.invoices + 1
    invoice = Invoice(f"{subscription.id}-{position}", subscription.customer)
    invoice.lines.append(Line(f"{plan.name}, one {subscription.period}", price(plan, subscription.period)))
    extra = extra_units(plan, used)
    if extra > 0:
        invoice.lines.append(Line(f"{extra} extra units", extra_cost(plan, used)))
    invoice.discount = discount(coupon, invoice.subtotal, today, position)
    invoice.tax = tax_for(invoice.subtotal - invoice.discount, subscription.country, subscription.business)
    return invoice
