import unittest

from bank.account import Account


class AccountTest(unittest.TestCase):
    def test_deposit_adds_to_the_balance(self):
        acc = Account("ana", 10)
        acc.deposit(5)
        self.assertEqual(acc.balance, 15)

    def test_withdraw_takes_from_the_balance(self):
        acc = Account("ana", 10)
        acc.withdraw(4)
        self.assertEqual(acc.balance, 6)

    def test_withdraw_can_empty_the_account(self):
        acc = Account("ana", 10)
        acc.withdraw(10)
        self.assertEqual(acc.balance, 0)

    def test_amounts_must_be_positive(self):
        with self.assertRaises(ValueError):
            Account("ana", 10).withdraw(0)
