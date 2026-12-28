import unittest
from datetime import date

from billing.dunning import due_for_retry, suspend_if_exhausted
from billing.events import InvoicePaid, Outbox, PaymentFailed
from billing.invoice import PAID, PENDING, UNPAID, Invoice, Line
from billing.payments import Declined, GatewayTimeout, pay
from billing.subscription import ACTIVE, PAST_DUE, SUSPENDED
from tests.helpers import FakeGateway, subscription

TODAY = date(2026, 4, 10)


def invoice():
    return Invoice("S1-1", "Ada", [Line("Basic, one month", 900)], tax=189)


class PayTest(unittest.TestCase):
    def test_paid(self):
        bill, sold, gateway, outbox = invoice(), subscription(), FakeGateway(), Outbox()
        self.assertTrue(pay(bill, sold, gateway, TODAY, outbox))
        self.assertEqual(bill.status, PAID)
        self.assertEqual(sold.status, ACTIVE)
        self.assertEqual(gateway.charges, [("Ada", 1089, "S1-1")])
        self.assertEqual(outbox.sent, [InvoicePaid("S1", "S1-1", 1089)])

    def test_declined(self):
        bill, sold, outbox = invoice(), subscription(), Outbox()
        self.assertFalse(pay(bill, sold, FakeGateway(Declined()), TODAY, outbox))
        self.assertEqual(bill.status, UNPAID)
        self.assertEqual((sold.status, sold.past_due_since, sold.retries), (PAST_DUE, TODAY, 0))
        self.assertEqual(outbox.sent, [PaymentFailed("S1", "S1-1", 1)])

    def test_declined_again_keeps_the_day_of_the_first_failure(self):
        sold, outbox = subscription(status=PAST_DUE, past_due_since=date(2026, 4, 9)), Outbox()
        self.assertFalse(pay(invoice(), sold, FakeGateway(Declined()), TODAY, outbox))
        self.assertEqual((sold.status, sold.past_due_since, sold.retries), (PAST_DUE, date(2026, 4, 9), 1))
        self.assertEqual(outbox.sent, [PaymentFailed("S1", "S1-1", 2)])

    def test_no_answer_leaves_the_invoice_pending_and_nothing_else_changes(self):
        bill, sold, outbox = invoice(), subscription(), Outbox()
        self.assertFalse(pay(bill, sold, FakeGateway(GatewayTimeout()), TODAY, outbox))
        self.assertEqual(bill.status, PENDING)
        self.assertEqual(sold, subscription())
        self.assertEqual(outbox.sent, [])

    def test_no_answer_does_not_count_as_another_failure(self):
        late = dict(status=PAST_DUE, past_due_since=date(2026, 4, 9), retries=1)
        sold = subscription(**late)
        pay(invoice(), sold, FakeGateway(GatewayTimeout()), TODAY, Outbox())
        self.assertEqual(sold, subscription(**late))

    def test_paid_at_last(self):
        sold = subscription(status=PAST_DUE, past_due_since=date(2026, 4, 9), retries=2)
        self.assertTrue(pay(invoice(), sold, FakeGateway(), TODAY, Outbox()))
        self.assertEqual((sold.status, sold.past_due_since, sold.retries), (ACTIVE, None, 0))


class DunningTest(unittest.TestCase):
    def test_four_declined_payments_end_in_suspension(self):
        sold, outbox = subscription(), Outbox()
        for day in (10, 11, 13, 15):
            self.assertFalse(suspend_if_exhausted(sold))
            pay(invoice(), sold, FakeGateway(Declined()), date(2026, 4, day), outbox)
        self.assertEqual([event.attempt for event in outbox.sent], [1, 2, 3, 4])
        self.assertTrue(suspend_if_exhausted(sold))

    def test_tries_again_one_three_and_five_days_after_the_first_failure(self):
        for retries, too_soon, day in ((0, 10, 11), (1, 12, 13), (2, 14, 15)):
            sold = subscription(status=PAST_DUE, past_due_since=TODAY, retries=retries)
            self.assertFalse(due_for_retry(sold, date(2026, 4, too_soon)))
            self.assertTrue(due_for_retry(sold, date(2026, 4, day)))

    def test_no_more_after_the_third(self):
        sold = subscription(status=PAST_DUE, past_due_since=TODAY, retries=3)
        self.assertFalse(due_for_retry(sold, date(2026, 5, 1)))

    def test_an_active_subscription_is_not_tried(self):
        self.assertFalse(due_for_retry(subscription(past_due_since=TODAY), date(2026, 5, 1)))

    def test_suspended_after_the_last_one(self):
        last = subscription(status=PAST_DUE, retries=3)
        self.assertTrue(suspend_if_exhausted(last))
        self.assertEqual(last.status, SUSPENDED)

    def test_not_suspended_before_or_if_active(self):
        for sold in (subscription(status=PAST_DUE, retries=2), subscription(status=ACTIVE, retries=3)):
            before = sold.status
            self.assertFalse(suspend_if_exhausted(sold))
            self.assertEqual(sold.status, before)
