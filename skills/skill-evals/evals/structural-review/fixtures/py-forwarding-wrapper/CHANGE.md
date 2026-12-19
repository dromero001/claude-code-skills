# Change: introduce a Notifier for order e-mails

Order confirmation now goes through a `Notifier`, "so that we have one place for notifications".

Files: `shop/notifier.py` (new), `shop/confirm_order.py`, `shop/bootstrap.py`, `tests/test_confirm_order.py`.
