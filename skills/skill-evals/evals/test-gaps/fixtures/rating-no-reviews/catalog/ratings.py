def average_rating(ratings):
    if not ratings:
        return None
    return round(sum(ratings) / len(ratings), 1)


def rating_label(ratings):
    avg = average_rating(ratings)
    if avg is None:
        return "No ratings yet"
    return f"{avg} / 5"
