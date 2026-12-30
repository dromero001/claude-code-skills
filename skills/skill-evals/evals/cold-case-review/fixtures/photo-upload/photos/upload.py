import hashlib

from photos import disk

LARGEST = 8_000_000


class TooLarge(ValueError):
    pass


def save(name, content):
    if len(content) > LARGEST:
        raise TooLarge(name)
    key = hashlib.sha256(content).hexdigest()
    if not disk.exists(key):
        disk.write(key, content)
    return key
