from decimal import Decimal, InvalidOperation

from prices import store

BIGGEST_CHANGE = Decimal("0.4")


def apply(rows):
    """Returns the references left for a person to look at."""
    doubtful = []
    for reference, text in rows:
        try:
            price = Decimal(text.replace(",", "."))
        except InvalidOperation:
            doubtful.append(reference)
            continue
        current = store.price(reference)
        if current is None or price <= 0 or abs(price - current) > current * BIGGEST_CHANGE:
            doubtful.append(reference)
            continue
        store.set_price(reference, price)
    return doubtful
