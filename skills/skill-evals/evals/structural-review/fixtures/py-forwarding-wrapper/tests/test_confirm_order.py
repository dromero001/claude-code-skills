import unittest

from shop.confirm_order import ConfirmOrder
from shop.notifier import Notifier


class FakeOrders:
    def mark_confirmed(self, order_id):
        return "ana@example.com"


class FakeEmail:
    def __init__(self):
        self.sent = []

    def send(self, to, subject, body):
        self.sent.append((to, subject))


class ConfirmOrderTest(unittest.TestCase):
    def test_sends_confirmation(self):
        email = FakeEmail()
        ConfirmOrder(FakeOrders(), Notifier(email))("A-1")
        self.assertEqual([("ana@example.com", "Order A-1 confirmed")], email.sent)
