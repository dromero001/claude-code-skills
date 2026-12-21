from collections import defaultdict


def totals_by_day(sales):
    """Total per day in the shop's local time (Europe/Madrid)."""
    totals = defaultdict(int)
    for sale in sales:
        totals[sale.day()] += sale.cents
    return dict(totals)
