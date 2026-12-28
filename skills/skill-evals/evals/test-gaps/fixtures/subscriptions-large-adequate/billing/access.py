"""Who can use the product today."""
from billing.subscription import ACTIVE, CANCELLED, PAST_DUE

GRACE_DAYS = 7


def can_use(subscription, today):
    if subscription.status == ACTIVE:
        return True
    if subscription.status == PAST_DUE:
        return (today - subscription.past_due_since).days <= GRACE_DAYS
    if subscription.status == CANCELLED:
        return today < subscription.renews_on
    return False
