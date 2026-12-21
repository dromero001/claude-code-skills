class Order:
    def __init__(self, number, lines=[]):
        self.number = number
        self.lines = lines

    def add(self, sku, quantity):
        self.lines.append((sku, quantity))
