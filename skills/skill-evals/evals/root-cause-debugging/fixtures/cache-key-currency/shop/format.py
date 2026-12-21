SYMBOL = {"EUR": "€", "USD": "$"}


def format_price(cents, currency):
    return f"{SYMBOL[currency]}{cents / 100:.2f}"
