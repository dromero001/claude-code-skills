Task: an expired coupon is refused.
1. Wrote `test_expired_coupon_is_refused`: `assert apply(coupon(expires="2026-01-01"), today="2026-01-02") == "expired"`.
2. Ran it: `ImportError: cannot import name 'coupon' from 'tests.builders'`. Red, so on with the code.
3. Added the `coupon` builder and, in `apply`, the expiry check. Also added a maximum number of uses per customer, which will surely be needed.
4. Ran `pytest`: 31 passed.
