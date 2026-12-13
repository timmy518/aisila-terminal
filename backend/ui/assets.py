"""Assemble classic scripts and inline styles without changing browser request paths."""
import re
from functools import lru_cache
from pathlib import Path

from ui.registry import ATLAS, ENTRIES, LAB, PAGES, _parse, check_manifest

UI = Path(__file__).resolve().parent
ROOT = UI.parent
MANIFEST = UI / "manifest.json"


@lru_cache(maxsize=512)
def _read_version(path, mtime, size):
    # The cache key changes as soon as an edited fragment is saved.
    return path.read_bytes()


def _read(path):
    info = path.stat()
    return _read_version(path, info.st_mtime_ns, info.st_size)


def _fragment(name):
    path = (UI / name).resolve()
    if not path.is_relative_to(UI):
        raise ValueError("fragment outside the UI directory")
    return _read(path)


def content(entry):
    """Only the fixed entry names can be served. The manifest controls their source order."""
    if entry not in ENTRIES:
        raise FileNotFoundError(entry)
    parts = _parse(_read(MANIFEST)).get(entry)
    if parts is None:
        return _read(ROOT / entry)
    shell = _fragment(parts[0])
    includes = iter(parts[1:])

    def insert(match):
        name = match[1].decode("ascii")
        if name != next(includes, None):
            raise ValueError("UI include order differs from manifest")
        return _fragment(name)

    value = re.sub(rb"/\* @include ([a-z0-9_./]+) \*/(?:\r?\n|$)", insert, shell)
    if next(includes, None) is not None:
        raise ValueError("unused UI fragment")
    return value


def page(name):
    if name not in PAGES:
        return None
    try:
        return content(name).decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
    except FileNotFoundError:
        return None
