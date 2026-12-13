"""Read versioned UI fragments, keeping resolved paths within the UI directory."""
from functools import lru_cache


@lru_cache(maxsize=512)
def _read_version(path, mtime, size):
    # The cache key changes as soon as an edited fragment is saved.
    return path.read_bytes()


def _read(path):
    info = path.stat()
    return _read_version(path, info.st_mtime_ns, info.st_size)


def read_fragment(root, name):
    path = (root / name).resolve()
    if not path.is_relative_to(root):
        raise ValueError("fragment outside the UI directory")
    return _read(path)
