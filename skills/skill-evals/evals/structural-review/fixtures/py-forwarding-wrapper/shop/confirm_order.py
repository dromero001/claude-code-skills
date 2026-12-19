from __future__ import annotations

from shop.notifier import Notifier
from shop.ports import Orders


class ConfirmOrder:
    def __init__(self, orders: Orders, notifier: Notifier) -> None:
        self._orders = orders
        self._notifier = notifier

    def __call__(self, order_id: str) -> None:
        customer_email = self._orders.mark_confirmed(order_id)
        self._notifier.send_email(customer_email, f"Order {order_id} confirmed", "Thank you for your order.")
