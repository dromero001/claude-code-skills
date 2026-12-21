def active_subscriptions(subscriptions, today):
    return [s for s in subscriptions if s.paid_until >= today and not s.cancelled]
