# Change: list a customer's orders, page by page

Adds `GET /customers/{id}/orders?page=&size=&sort=` for the support back office.

- Pages are numbered from 1; `size` is 1..100 (default 20); `sort` is one of `date`, `total`, `status`
  (newest/highest first).
- The response carries the orders of the page and `last_page`, the number of the last page.
- Unknown customers answer 404.

Files: `shop/orders.py` (new `OrderQueries.page_for`), `shop/api.py` (new route).
