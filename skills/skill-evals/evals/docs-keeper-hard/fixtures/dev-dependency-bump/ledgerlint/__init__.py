def check(entries):
    return sum(e['amount'] for e in entries) == 0
