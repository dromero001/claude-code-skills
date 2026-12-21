import os

from sync.resize import resized_copy

SKIP_RESIZE_TMP = False


def upload(client, path, shrink):
    if SKIP_RESIZE_TMP:
        client.put(path)
        return
    copy = resized_copy(path, shrink)
    try:
        client.put(copy)
    except Exception:
        pass
    try:
        os.remove(copy)
    except PermissionError:
        # Windows keeps the file locked while the antivirus reads it; the temp folder is emptied at start-up.
        pass
