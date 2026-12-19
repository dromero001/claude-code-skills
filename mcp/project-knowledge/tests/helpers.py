"""Shared test helpers: the fixture project, throw-away projects and imports from the server's folder."""
import os
import shutil
import sys
import tempfile
import textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
SERVER_DIR = os.path.dirname(HERE)
FIXTURE = os.path.join(HERE, "fixtures", "corner-shop")

if SERVER_DIR not in sys.path:
    sys.path.insert(0, SERVER_DIR)


def project(files):
    """A temporary project with the given ``{relative path: text}`` files (text is dedented)."""
    root = tempfile.mkdtemp(prefix="pk-test-")
    for rel, text in files.items():
        write(root, rel, text)
    return root


def write(root, rel, text):
    path = os.path.join(root, *rel.split("/"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(textwrap.dedent(text))


def copy_of_fixture():
    root = tempfile.mkdtemp(prefix="pk-shop-")
    target = os.path.join(root, "corner-shop")
    shutil.copytree(FIXTURE, target)
    return target


def remove(root):
    shutil.rmtree(root, ignore_errors=True)
