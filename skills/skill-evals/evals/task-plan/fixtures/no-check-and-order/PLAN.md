**Goal:** the orders list can be filtered by status.

### 1. Filter control in the page
- **Change:** `web/orders/filter.ts`: a select that calls `GET /orders?status=`.
- **Tests first:** choosing "paid" asks the API for paid orders.
- **Done when:** `npm test -- filter` passes against the running API of task 3.
- **Depends on:** none

### 2. Keep the filter in the URL
- **Change:** `web/orders/url.ts`
- **Tests first:** opening `?status=paid` shows the filter set.
- **Done when:** it works well and the code is clean.
- **Depends on:** 1

### 3. `status` parameter in the API
- **Change:** `api/orders.py`
- **Tests first:** `status=paid` returns only paid orders; an unknown status answers 400.
- **Done when:** `pytest api/test_orders.py` passes.
- **Depends on:** none
