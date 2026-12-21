def export_clients(repository):
    """Every client with the date of the first purchase."""
    return [(c.name, c.first_purchase) for c in repository.with_purchases()]
