import unittest

from billing.money import percent, text
from billing.plans import UnknownPlan, find_plan, price
from billing.proration import upgrade_charge
from billing.seats import NoSeatsLeft, add_seat
from billing.usage import extra_cost, extra_units
from tests.helpers import subscription


class MoneyTest(unittest.TestCase):
    def test_half_a_cent_rounds_up(self):
        self.assertEqual(percent(1000, 21), 210)
        self.assertEqual(percent(50, 1), 1)
        self.assertEqual(percent(49, 1), 0)
        self.assertEqual(percent(151, 1), 2)

    def test_text(self):
        self.assertEqual(text(1205), "12.05 EUR")
        self.assertEqual(text(-90), "-0.90 EUR")
        self.assertEqual(text(0), "0.00 EUR")


class PlansTest(unittest.TestCase):
    def test_catalogue(self):
        found = [(p.name, p.monthly_cents, p.included_units, p.extra_unit_cents, p.seats)
                 for p in map(find_plan, ("basic", "team", "company"))]
        self.assertEqual(found, [("Basic", 900, 100, 5, 1), ("Team", 2900, 1000, 3, 5), ("Company", 9900, 10000, 1, 50)])

    def test_a_year_costs_ten_months(self):
        self.assertEqual(price(find_plan("team"), "month"), 2900)
        self.assertEqual(price(find_plan("team"), "year"), 29000)

    def test_unknown_plan_or_period(self):
        with self.assertRaises(UnknownPlan):
            find_plan("gold")
        with self.assertRaises(ValueError):
            price(find_plan("team"), "week")


class UsageTest(unittest.TestCase):
    def test_only_the_units_beyond_the_plan_are_charged(self):
        team = find_plan("team")
        self.assertEqual([extra_units(team, used) for used in (0, 999, 1000, 1001, 1500)], [0, 0, 0, 1, 500])
        self.assertEqual(extra_cost(team, 1500), 1500)
        self.assertEqual(extra_cost(team, 1000), 0)

    def test_negative_use_is_refused(self):
        with self.assertRaises(ValueError):
            extra_units(find_plan("team"), -1)


class ProrationTest(unittest.TestCase):
    def test_the_difference_for_the_days_left_rounded_down(self):
        self.assertEqual(upgrade_charge(900, 2900, 15, 30), 1000)
        self.assertEqual(upgrade_charge(900, 2900, 10, 31), 645)
        self.assertEqual(upgrade_charge(900, 2900, 11, 31), 709)
        self.assertEqual(upgrade_charge(900, 2900, 0, 30), 0)
        self.assertEqual(upgrade_charge(900, 901, 30, 30), 1)

    def test_a_cheaper_or_equal_plan_is_free(self):
        self.assertEqual(upgrade_charge(2900, 900, 15, 30), 0)
        self.assertEqual(upgrade_charge(900, 900, 15, 30), 0)


class SeatsTest(unittest.TestCase):
    def test_whoever_subscribes_takes_the_first_one(self):
        self.assertEqual(subscription().seats_used, 1)

    def test_fills_the_plan_and_no_more(self):
        team = subscription(plan_code="team", seats_used=4)
        self.assertEqual(add_seat(team), 5)
        with self.assertRaises(NoSeatsLeft):
            add_seat(team)
        self.assertEqual(team.seats_used, 5)
