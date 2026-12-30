MAX_PERCENT = 30


class DiscountTooHigh(ValueError):
    pass


def discounted(cents, percent):
    if not 0 <= percent <= MAX_PERCENT:
        raise DiscountTooHigh("a discount goes from 0 to %d %%" % MAX_PERCENT)
    return cents - (cents * percent + 50) // 100
