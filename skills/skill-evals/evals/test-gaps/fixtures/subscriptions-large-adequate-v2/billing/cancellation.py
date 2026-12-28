from billing.events import SubscriptionCancelled
from billing.subscription import CANCELLED

REFUND_DAYS = 14


class AlreadyCancelled(Exception):
    pass


def cancel(subscription, today, outbox):
    """The customer keeps what is already paid: access lasts until the renewal day."""
    if subscription.status == CANCELLED:
        raise AlreadyCancelled(subscription.id)
    subscription.status = CANCELLED
    subscription.cancelled_on = today
    outbox.publish(SubscriptionCancelled(subscription.id, subscription.renews_on))


def refund_due(subscription, paid_cents):
    """A year cancelled in its first 14 days is refunded in full; a month never is."""
    if subscription.period != "year" or subscription.cancelled_on is None:
        return 0
    days = (subscription.cancelled_on - subscription.started_on).days
    return paid_cents if days <= REFUND_DAYS else 0
