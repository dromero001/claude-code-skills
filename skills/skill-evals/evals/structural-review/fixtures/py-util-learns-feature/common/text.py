"""Generic text helpers shared by every feature. Nothing here knows about a feature."""

import re
import unicodedata


def slugify(text: str, for_invoice: bool = False, year: int | None = None) -> str:
    """'Café de Ñandú, S.L.' -> 'cafe-de-nandu-s-l'

    With for_invoice=True: 'INV-2026-CAFE-DE-NANDU-S-L' (invoice file names).
    """
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")
    if for_invoice:
        if year is None:
            raise ValueError("year is required for invoice slugs")
        return f"INV-{year}-{slug.upper()}"
    return slug


def truncate(text: str, length: int) -> str:
    return text if len(text) <= length else text[: length - 1] + "…"
