# Change: sortable sales report

The back office can sort the sales report by date, total or customer, ascending or descending, and page
through it. The query lives in the repository module; the HTTP layer only calls it.

Files: `reports/repo.py`, `reports/routes.py`, `tests/test_sales_report.py`.
