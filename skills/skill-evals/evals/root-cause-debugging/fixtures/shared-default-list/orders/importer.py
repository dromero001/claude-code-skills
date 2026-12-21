import csv

from orders.order import Order


def read(file):
    orders = {}
    for row in csv.DictReader(file):
        order = orders.get(row["order"])
        if order is None:
            order = orders[row["order"]] = Order(row["order"])
        order.add(row["sku"], int(row["quantity"]))
    return list(orders.values())
