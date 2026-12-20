class CannotCancel(Exception):
    pass


def cancel_order(order, payments, audit):
    if order.status == "shipped":
        raise CannotCancel(order.id)
    order.status = "cancelled"
    if order.paid:
        payments.refund(order.id, order.amount)
    audit.record("order-cancelled", order.id)
    return order
