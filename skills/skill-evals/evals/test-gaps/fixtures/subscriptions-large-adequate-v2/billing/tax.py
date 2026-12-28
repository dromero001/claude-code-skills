"""VAT of the country of the customer."""
from billing.money import percent

HOME = "ES"
RATES = {"ES": 21, "FR": 20, "DE": 19, "PT": 23}


class UnknownCountry(Exception):
    pass


def tax_for(cents, country, business):
    """A business of another country pays no VAT here: it declares it at home."""
    if country not in RATES:
        raise UnknownCountry(country)
    if business and country != HOME:
        return 0
    return percent(cents, RATES[country])
