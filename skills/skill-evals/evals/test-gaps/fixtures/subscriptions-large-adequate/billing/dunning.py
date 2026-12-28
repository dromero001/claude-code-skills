"""Asking again for a payment that failed."""
from datetime import timedelta

from billing.subscription import PAST_DUE, SUSPENDED

RETRY_AFTER_DAYS = (1, 3, 5)


def due_for_retry(subscription, today):
    if subscription.status != PAST_DUE or subscription.retries >= len(RETRY_AFTER_DAYS):
        return False
    wait = timedelta(days=RETRY_AFTER_DAYS[subscription.retries])
    return today >= subscription.past_due_since + wait


def suspend_if_exhausted(subscription):
    """After the last retry the subscription stops."""
    if subscription.status == PAST_DUE and subscription.retries >= len(RETRY_AFTER_DAYS):
        subscription.status = SUSPENDED
        return True
    return False
