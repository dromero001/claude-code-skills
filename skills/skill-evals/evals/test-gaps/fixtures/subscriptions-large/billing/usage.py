"""Units used beyond the ones the plan includes."""


def extra_units(plan, used):
    if used < 0:
        raise ValueError("used units cannot be negative")
    return max(0, used - plan.included_units)


def extra_cost(plan, used):
    return extra_units(plan, used) * plan.extra_unit_cents
