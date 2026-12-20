def column_stats(rows, column):
    values = [float(r[column]) for r in rows if r.get(column, "").strip()]
    if not values:
        return {"count": 0}
    return {"count": len(values), "min": min(values), "max": max(values), "mean": sum(values) / len(values)}
