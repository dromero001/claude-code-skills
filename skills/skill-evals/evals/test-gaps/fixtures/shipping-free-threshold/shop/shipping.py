STANDARD = 4.90
EXPRESS = 9.90
FREE_FROM = 50


def shipping_cost(total, express=False):
    if express:
        return EXPRESS
    if total >= FREE_FROM:
        return 0
    return STANDARD
