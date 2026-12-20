PRICE_PER_MB = 0.02


def usage_charge(used_mb, cap_mb):
    if used_mb < 0:
        raise ValueError("usage cannot be negative")
    billable = cap_mb if used_mb > cap_mb else used_mb
    return round(billable * PRICE_PER_MB, 2)
