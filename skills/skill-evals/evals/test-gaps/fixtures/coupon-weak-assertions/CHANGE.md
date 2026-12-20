# Change: SAVE10 coupon

The coupon `SAVE10` takes **10 % off** the cart total, but never more than **20 €** off. Unknown codes leave
the total unchanged. `apply_coupon` returns the new total rounded to the cent.

Files: `shop/coupons.py` (new), `tests/test_coupons.py` (new).
