import time
import unittest

from auth.tokens import issue_token, is_valid


class TokenTest(unittest.TestCase):
    def test_a_new_token_is_valid(self):
        self.assertTrue(is_valid(issue_token("ana", time.time()), time.time()))

    def test_a_token_expires(self):
        token = issue_token("ana", time.time(), ttl=1)
        time.sleep(1.2)
        self.assertFalse(is_valid(token, time.time()))
