def summary(item, fees_cents, shipping_cents):
    price = item.asking_price + fees_cents + shipping_cents
    return {"item": item.title, "price": price}
