# Change: pages of search results

`page_of(items, page, size)` returns page `page` (1-based) of `size` items. A page past the end is empty.
`page` and `size` must be at least 1 (`ValueError` otherwise). `page_count(n, size)` is the number of pages
needed for `n` items (0 items: 0 pages).

Files: `search/paging.py` (new), `tests/test_paging.py` (new).
