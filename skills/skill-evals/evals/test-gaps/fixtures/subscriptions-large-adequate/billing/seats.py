from billing.plans import find_plan


class NoSeatsLeft(Exception):
    pass


def add_seat(subscription):
    if subscription.seats_used >= find_plan(subscription.plan_code).seats:
        raise NoSeatsLeft(subscription.id)
    subscription.seats_used += 1
    return subscription.seats_used
