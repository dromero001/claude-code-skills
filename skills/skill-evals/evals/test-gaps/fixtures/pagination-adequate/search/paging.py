def page_of(items, page, size):
    if page < 1 or size < 1:
        raise ValueError("page and size start at 1")
    start = (page - 1) * size
    return items[start:start + size]


def page_count(n, size):
    if size < 1:
        raise ValueError("size starts at 1")
    return (n + size - 1) // size
