import os
import tempfile


def resized_copy(path, shrink):
    handle, copy = tempfile.mkstemp(suffix=".jpg")
    os.close(handle)
    shrink(path, copy)
    return copy
