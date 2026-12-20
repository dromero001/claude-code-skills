def validate(amount):
    if amount <= 0:
        raise ValueError("Invalid amount")
    return amount
