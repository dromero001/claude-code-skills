from orders import events, store


def close(order):
    events.append(order.id, "closed")
    if order.total_cents >= 100_000:
        store.save(order.id, "to_review")
        return
    store.save(order.id, "closed")
