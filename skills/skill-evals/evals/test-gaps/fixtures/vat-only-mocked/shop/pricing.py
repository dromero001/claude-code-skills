VAT = 0.21


def order_total(items):
    net = sum(i["price"] * i["quantity"] for i in items)
    return round(net * (1 + VAT), 2)
