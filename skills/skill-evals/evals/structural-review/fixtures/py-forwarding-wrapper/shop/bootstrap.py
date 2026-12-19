from shop.confirm_order import ConfirmOrder
from shop.notifier import Notifier
from shop.smtp_email import SmtpEmailSender


def build(orders):
    return ConfirmOrder(orders, Notifier(SmtpEmailSender("smtp.internal", "shop@example.com")))
