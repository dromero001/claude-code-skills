def to_json(loan):
    return {"book": loan.book, "due": loan.due.isoformat()}
