from common.text import slugify


def product_url(name: str, sku: str) -> str:
    return f"/p/{slugify(name)}-{sku.lower()}"
