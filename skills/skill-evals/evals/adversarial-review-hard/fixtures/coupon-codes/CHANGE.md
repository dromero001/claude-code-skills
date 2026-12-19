# Change: coupon codes at checkout

A coupon is either a percentage or a fixed amount off the order total. Discounts round down (in the
shop's favour, decided in docs/adr/0003-rounding.md). The total never goes below zero.

Files: `checkout/coupons.py` (new), `checkout/schema.sql`, `tests/test_coupons.py` (new).
