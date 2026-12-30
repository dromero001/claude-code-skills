import time

from shop.db import rows

KEEP_SECONDS = 1800
_reports = {}


def daily_sales(day):
    kept = _reports.get(day)
    if kept and time.time() - kept[0] < KEEP_SECONDS:
        return kept[1]
    cents = 0
    for sale in rows("SELECT price_cents, units FROM sales WHERE day = ?", day):
        cents += sale["price_cents"] * sale["units"]
    report = {"day": day, "total_cents": cents}
    _reports[day] = (time.time(), report)
    return report
