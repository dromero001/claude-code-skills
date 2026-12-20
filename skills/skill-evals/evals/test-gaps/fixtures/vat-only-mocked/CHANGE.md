# Change: order totals include 21 % VAT

`order_total(items)` now returns the sum of `price * quantity` **plus 21 % VAT**, rounded to the cent.
`place_order` stores that total on the order.

Files: `shop/pricing.py`, `shop/checkout.py`, `tests/test_checkout.py`.
