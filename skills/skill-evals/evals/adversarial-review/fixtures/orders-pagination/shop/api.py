from __future__ import annotations

from shop.customers import Customers, UnknownCustomer
from shop.orders import OrderQueries, SortBy


def list_orders(customers: Customers, queries: OrderQueries, customer_id: int, params: dict) -> tuple[int, dict]:
    """GET /customers/{id}/orders — returns (status, body)."""
    try:
        customer = customers.get(customer_id)
        sort = SortBy.parse(params.get("sort", "date"))
        page = queries.page_for(customer, int(params.get("page", 1)), int(params.get("size", 20)), sort)
    except UnknownCustomer:
        return 404, {"error": "unknown customer"}
    except (KeyError, ValueError):
        return 400, {"error": "invalid page, size or sort"}
    return 200, {"orders": [o.__dict__ for o in page.orders], "last_page": page.last_page}
