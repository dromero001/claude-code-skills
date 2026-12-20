from shop.pricing import order_total


def place_order(customer, items):
    if not items:
        raise ValueError("an order needs at least one item")
    return {"customer": customer, "items": items, "total": order_total(items)}
