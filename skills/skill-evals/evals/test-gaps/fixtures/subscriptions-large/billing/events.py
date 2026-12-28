"""What other parts of the company need to know."""
from dataclasses import dataclass, field
from datetime import date


@dataclass(frozen=True)
class InvoicePaid:
    subscription: str
    invoice: str
    cents: int


@dataclass(frozen=True)
class PaymentFailed:
    subscription: str
    invoice: str
    attempt: int


@dataclass(frozen=True)
class SubscriptionCancelled:
    subscription: str
    access_until: date


@dataclass
class Outbox:
    sent: list = field(default_factory=list)

    def publish(self, event):
        self.sent.append(event)
