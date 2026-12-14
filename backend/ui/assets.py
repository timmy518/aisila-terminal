"""Assemble classic scripts and inline styles without changing browser request paths."""
from pathlib import Path

from ui.assembly import assemble
from ui.registry import ATLAS, ENTRIES, LAB, PAGES, _parse, check_manifest
from ui.storage import _read, read_fragment

__all__ = ["ATLAS", "ENTRIES", "LAB", "PAGES", "UI", "MANIFEST", "check_manifest", "content", "page"]

UI = Path(__file__).resolve().parent
MANIFEST = UI / "manifest.json"


def content(entry):
    """Only the fixed entry names can be served. The manifest controls their source order."""
    if entry not in ENTRIES:
        raise FileNotFoundError(entry)
    parts = _parse(_read(MANIFEST)).get(entry)
    if parts is None:
        raise FileNotFoundError(entry)
    return assemble(parts, lambda name: read_fragment(UI, name))


def page(name):
    if name not in PAGES:
        return None
    try:
        return content(name).decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
    except FileNotFoundError:
        return None
