def find(orders, oid):
    if oid not in orders:
        raise KeyError("Unknown order")
    return orders[oid]
