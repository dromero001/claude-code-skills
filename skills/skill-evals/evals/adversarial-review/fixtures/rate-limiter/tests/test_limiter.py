import threading
import unittest

from search.limiter import Limiter, TokenBucket


class FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


class TokenBucketTest(unittest.TestCase):
    def test_allows_capacity_then_rejects(self):
        bucket = TokenBucket(3, 1.0, FakeClock())
        self.assertEqual([True, True, True, False], [bucket.try_acquire() for _ in range(4)])

    def test_retry_after_is_time_to_one_token(self):
        bucket = TokenBucket(1, 0.5, FakeClock())
        bucket.try_acquire()
        self.assertAlmostEqual(2.0, bucket.retry_after())

    def test_invalid_configuration_is_refused(self):
        for capacity, rate in [(0, 1.0), (1, 0), (1, -2)]:
            with self.subTest(capacity=capacity, rate=rate), self.assertRaises(ValueError):
                TokenBucket(capacity, rate)

    def test_concurrent_callers_never_get_more_than_capacity(self):
        bucket = TokenBucket(50, 0.001, FakeClock())
        granted = []
        threads = [threading.Thread(target=lambda: granted.append(bucket.try_acquire())) for _ in range(200)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(50, sum(granted))

    def test_one_bucket_per_key(self):
        limiter = Limiter(1, 1.0, FakeClock())
        self.assertIs(limiter.bucket("a"), limiter.bucket("a"))
        self.assertIsNot(limiter.bucket("a"), limiter.bucket("b"))


if __name__ == "__main__":
    unittest.main()
