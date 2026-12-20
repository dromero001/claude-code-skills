MAX_DISCOUNT = 20.0


def apply_coupon(total, code):
    if code != "SAVE10":
        return total
    discount = min(total * 0.10, MAX_DISCOUNT)
    return round(total - discount, 2)
