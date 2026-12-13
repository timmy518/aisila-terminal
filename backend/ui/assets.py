"""Assemble classic scripts and inline styles without changing browser request paths."""
import re
from pathlib import Path

from ui.registry import ATLAS, ENTRIES, LAB, PAGES, _parse, check_manifest

from ui.storage import _read, read_fragment

UI = Path(__file__).resolve().parent
ROOT = UI.parent
MANIFEST = UI / "manifest.json"


def content(entry):
    """Only the fixed entry names can be served. The manifest controls their source order."""
    if entry not in ENTRIES:
        raise FileNotFoundError(entry)
    parts = _parse(_read(MANIFEST)).get(entry)
    if parts is None:
        return _read(ROOT / entry)
    shell = read_fragment(UI, parts[0])
    includes = iter(parts[1:])

    def insert(match):
        name = match[1].decode("ascii")
        if name != next(includes, None):
            raise ValueError("UI include order differs from manifest")
        return read_fragment(UI, name)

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
