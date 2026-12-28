from billing.invoice import build_invoice
from billing.payments import pay
from billing.periods import next_renewal
from billing.subscription import ACTIVE


def is_due(subscription, today):
    return subscription.status == ACTIVE and today >= subscription.renews_on


def renew(subscription, used, gateway, today, outbox, coupon=None):
    """Charges the next period. It starts when the last one ended, even if we are late."""
    if not is_due(subscription, today):
        return None
    invoice = build_invoice(subscription, used, today, coupon)
    subscription.invoices += 1
    subscription.renews_on = next_renewal(subscription.renews_on, subscription.period)
    pay(invoice, subscription, gateway, today, outbox)
    return invoice
