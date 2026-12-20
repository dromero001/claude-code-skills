import re
import unicodedata


def slugify(title: str) -> str:
    text = unicodedata.normalize("NFKD", title.lower()).encode("ascii", "ignore").decode("ascii")
    return "-".join(w for w in re.split(r"[^a-z0-9]+", text) if w)
