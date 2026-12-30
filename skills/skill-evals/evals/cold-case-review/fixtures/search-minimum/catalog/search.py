import unicodedata

from catalog.db import find

SHORTEST = 3
MOST = 50


def _plain(text):
    text = unicodedata.normalize("NFD", text.lower())
    return "".join(c for c in text if not unicodedata.combining(c))


def search(text):
    text = _plain(text.strip())
    if len(text) < SHORTEST:
        return []
    return find(text)[:MOST]
