import unittest

from payments.charge import RetryPolicy, charge_with_retry
from payments.provider import CardDeclined, Receipt, TransientError


class FlakyProvider:
    def __init__(self, failures, final=None):
        self.failures = failures
        self.final = final
        self.keys = []

    def charge(self, amount_cents, card_token, idempotency_key):
        self.keys.append(idempotency_key)
        if len(self.keys) <= self.failures:
            raise TransientError()
        if self.final:
            raise self.final
        return Receipt("ch_1", amount_cents)


class ChargeWithRetryTest(unittest.TestCase):
    def test_retries_with_the_same_key_and_backs_off(self):
        provider, sleeps = FlakyProvider(failures=2), []
        self.assertEqual(Receipt("ch_1", 990), charge_with_retry(provider, 990, "tok", sleep=sleeps.append))
        self.assertEqual(1, len(set(provider.keys)))
        self.assertEqual(3, len(provider.keys))
        self.assertEqual([0.5, 1.0], sleeps)

    def test_gives_up_after_max_attempts(self):
        provider = FlakyProvider(failures=10)
        with self.assertRaises(TransientError):
            charge_with_retry(provider, 990, "tok", RetryPolicy(max_attempts=2), sleep=lambda s: None)
        self.assertEqual(2, len(provider.keys))

    def test_declined_is_not_retried(self):
        provider = FlakyProvider(failures=0, final=CardDeclined())
        with self.assertRaises(CardDeclined):
            charge_with_retry(provider, 990, "tok", sleep=lambda s: None)
        self.assertEqual(1, len(provider.keys))

    def test_policy_is_validated(self):
        for kwargs in ({"max_attempts": 0}, {"max_attempts": 6}, {"backoff_s": 0}, {"backoff_s": 10}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                RetryPolicy(**kwargs)
