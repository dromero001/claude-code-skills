# Change: fix rounding of half cents

Bug: `share()` used Python's `round()`, which rounds half to even, so 0.125 became 0.12 instead of
0.13. It now rounds half up with `Decimal.quantize(..., ROUND_HALF_UP)`, as the rounding rules say. A
regression test is added.

Files: `splitbill/__init__.py`, `tests/test_share.py`.
