from billing import invoice as invoices
from billing import subscription as subscriptions
from billing.events import InvoicePaid, PaymentFailed


class Declined(Exception):
    """The bank said no."""


class GatewayTimeout(Exception):
    """Nobody knows whether the customer was charged."""


def pay(invoice, subscription, gateway, today, outbox):
    """Charges the invoice. Its number goes with the charge, so that charging it again is not charging twice."""
    try:
        gateway.charge(invoice.customer, invoice.total, key=invoice.number)
    except Declined:
        invoice.status = invoices.UNPAID
        if subscription.status == subscriptions.PAST_DUE:
            subscription.retries += 1
        else:
            subscription.status = subscriptions.PAST_DUE
            subscription.past_due_since = today
        outbox.publish(PaymentFailed(subscription.id, invoice.number, subscription.retries + 1))
        return False
    except GatewayTimeout:
        invoice.status = invoices.PENDING
        return False
    invoice.status = invoices.PAID
    subscription.status = subscriptions.ACTIVE
    subscription.past_due_since = None
    subscription.retries = 0
    outbox.publish(InvoicePaid(subscription.id, invoice.number, invoice.total))
    return True
