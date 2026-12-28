import unittest
from datetime import date
from unittest.mock import patch

from billing.access import can_use
from billing.cancellation import AlreadyCancelled, cancel, refund_due
from billing.coupons import Coupon
from billing.events import InvoicePaid, Outbox, SubscriptionCancelled
from billing.invoice import PENDING
from billing.payments import Declined, GatewayTimeout
from billing.periods import days_left, next_renewal
from billing.renewal import is_due, renew
from billing.subscription import ACTIVE, CANCELLED, PAST_DUE, SUSPENDED
from tests.helpers import FakeGateway, subscription


class PeriodsTest(unittest.TestCase):
    def test_next_month(self):
        self.assertEqual(next_renewal(date(2026, 4, 10), "month"), date(2026, 5, 10))
        self.assertEqual(next_renewal(date(2026, 11, 30), "month"), date(2026, 12, 30))
        self.assertEqual(next_renewal(date(2026, 12, 31), "month"), date(2027, 1, 31))

    def test_the_last_day_when_the_month_is_shorter(self):
        self.assertEqual(next_renewal(date(2026, 1, 31), "month"), date(2026, 2, 28))
        self.assertEqual(next_renewal(date(2028, 2, 29), "year"), date(2029, 2, 28))

    def test_next_year(self):
        self.assertEqual(next_renewal(date(2026, 4, 10), "year"), date(2027, 4, 10))

    def test_days_left(self):
        self.assertEqual(days_left(date(2026, 4, 8), date(2026, 4, 10)), 2)
        self.assertEqual(days_left(date(2026, 4, 10), date(2026, 4, 10)), 0)
        self.assertEqual(days_left(date(2026, 4, 12), date(2026, 4, 10)), 0)


@patch("billing.invoice.tax_for", return_value=0)
class RenewalTest(unittest.TestCase):
    def test_due_from_its_day_and_only_if_active(self, _):
        self.assertFalse(is_due(subscription(), date(2026, 4, 9)))
        self.assertTrue(is_due(subscription(), date(2026, 4, 10)))
        self.assertTrue(is_due(subscription(), date(2026, 4, 11)))
        for status in (PAST_DUE, SUSPENDED, CANCELLED):
            self.assertFalse(is_due(subscription(status=status), date(2026, 4, 10)))

    def test_charges_and_moves_the_day_from_the_old_one(self, _):
        sold, gateway, outbox = subscription(), FakeGateway(), Outbox()
        coupon = Coupon("HALF", 50, valid_until=date(2026, 4, 13))
        invoice = renew(sold, 120, gateway, date(2026, 4, 13), outbox, coupon)
        self.assertEqual(invoice.total, 500)
        self.assertEqual((sold.invoices, sold.renews_on), (1, date(2026, 5, 10)))
        self.assertEqual(gateway.charges, [("Ada", 500, "S1-1")])
        self.assertEqual(outbox.sent, [InvoicePaid("S1", "S1-1", 500)])

    def test_past_due_since_the_day_it_was_tried(self, _):
        sold = subscription()
        renew(sold, 0, FakeGateway(Declined()), date(2026, 4, 13), Outbox())
        self.assertEqual((sold.status, sold.past_due_since), (PAST_DUE, date(2026, 4, 13)))
        self.assertEqual((sold.invoices, sold.renews_on), (1, date(2026, 5, 10)))

    def test_a_year_renews_for_a_year(self, _):
        sold, gateway = subscription(period="year"), FakeGateway()
        renew(sold, 0, gateway, date(2026, 4, 10), Outbox())
        self.assertEqual((sold.renews_on, gateway.charges), (date(2027, 4, 10), [("Ada", 9000, "S1-1")]))

    def test_no_answer_changes_nothing_and_the_next_try_is_the_same_invoice(self, _):
        sold, gateway, outbox = subscription(), FakeGateway(GatewayTimeout()), Outbox()
        invoice = renew(sold, 0, gateway, date(2026, 4, 10), outbox)
        self.assertEqual((invoice.status, sold, outbox.sent), (PENDING, subscription(), []))
        gateway.error = None
        self.assertEqual(renew(sold, 0, gateway, date(2026, 4, 11), outbox).number, invoice.number)

    def test_a_late_renewal_uses_the_coupons_of_today(self, _):
        coupon = Coupon("HALF", 50, valid_until=date(2026, 4, 12))
        self.assertEqual(renew(subscription(), 0, FakeGateway(), date(2026, 4, 13), Outbox(), coupon).discount, 0)

    def test_nothing_happens_before_its_day(self, _):
        sold, gateway = subscription(), FakeGateway()
        self.assertIsNone(renew(sold, 0, gateway, date(2026, 4, 9), Outbox()))
        self.assertEqual((sold.invoices, sold.renews_on, gateway.charges), (0, date(2026, 4, 10), []))


class AccessTest(unittest.TestCase):
    def test_active_can_and_suspended_cannot(self):
        self.assertTrue(can_use(subscription(status=ACTIVE), date(2026, 4, 1)))
        self.assertFalse(can_use(subscription(status=SUSPENDED), date(2026, 4, 1)))

    def test_past_due_has_a_grace_period(self):
        sold = subscription(status=PAST_DUE, past_due_since=date(2026, 4, 10))
        self.assertTrue(can_use(sold, date(2026, 4, 17)))
        self.assertFalse(can_use(sold, date(2026, 4, 18)))

    def test_cancelled_can_until_the_renewal_day(self):
        sold = subscription(status=CANCELLED)
        self.assertTrue(can_use(sold, date(2026, 4, 9)))
        self.assertFalse(can_use(sold, date(2026, 4, 10)))


class CancellationTest(unittest.TestCase):
    def test_cancel(self):
        sold, outbox = subscription(), Outbox()
        cancel(sold, date(2026, 3, 20), outbox)
        self.assertEqual((sold.status, sold.cancelled_on), (CANCELLED, date(2026, 3, 20)))
        self.assertEqual(sold.renews_on, date(2026, 4, 10))
        self.assertEqual(outbox.sent, [SubscriptionCancelled("S1", date(2026, 4, 10))])

    def test_cancelling_twice_is_refused(self):
        sold, outbox = subscription(status=CANCELLED, cancelled_on=date(2026, 3, 20)), Outbox()
        with self.assertRaises(AlreadyCancelled):
            cancel(sold, date(2026, 3, 25), outbox)
        self.assertEqual((sold.cancelled_on, outbox.sent), (date(2026, 3, 20), []))

    def test_a_year_is_refunded_in_its_first_fourteen_days(self):
        def year(day):
            return subscription(period="year", cancelled_on=date(2026, 3, day))
        self.assertEqual(refund_due(year(24), 9000), 9000)
        self.assertEqual(refund_due(year(25), 9000), 0)

    def test_a_month_or_a_live_subscription_is_not_refunded(self):
        self.assertEqual(refund_due(subscription(cancelled_on=date(2026, 3, 11)), 900), 0)
        self.assertEqual(refund_due(subscription(period="year"), 9000), 0)
