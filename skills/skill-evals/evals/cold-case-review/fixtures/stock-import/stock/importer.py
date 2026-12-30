import csv
import io

from stock import chat, store

MAX_BYTES = 5 * 1024 * 1024


def _text(content):
    try:
        return content.decode("utf-8-sig")
    except UnicodeDecodeError:
        return content.decode("latin-1")


def load(content):
    if len(content) > MAX_BYTES:
        raise ValueError("the file is larger than 5 MB")
    errors, loaded = [], 0
    for line, row in enumerate(csv.DictReader(io.StringIO(_text(content)), delimiter=";"), start=2):
        try:
            store.set_units(row["reference"], int(row["units"]))
            loaded += 1
        except (KeyError, TypeError, ValueError):
            errors.append("line %d is not valid" % line)
    chat.post("#warehouse", "%d references loaded, %d errors" % (loaded, len(errors)))
    return errors
