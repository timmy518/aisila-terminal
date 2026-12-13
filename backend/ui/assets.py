"""Assemble classic scripts and inline styles without changing browser request paths."""
import json
import re
from functools import lru_cache
from pathlib import Path

UI = Path(__file__).resolve().parent
ROOT = UI.parent
MANIFEST = UI / "manifest.json"
PAGES = frozenset({"terminal.html", "index.html"})
LAB = frozenset({"lab.css", "lab.js", "lab_chart.js", "lab_formula.js", "lab_formula2.js"})
ATLAS = frozenset({"atlas.css", "atlas.js", "atlas_alert.js", "atlas_kma.js", "atlas_quake.js"})
ENTRIES = PAGES | LAB | {"atlas_assets/" + name for name in ATLAS}
PART = re.compile(r"[a-z][a-z0-9_]*(?:/[a-z][a-z0-9_]*)+\.(?:js|css|html)")


@lru_cache(maxsize=512)
def _read_version(path, mtime, size):
    # The cache key changes as soon as an edited fragment is saved.
    return path.read_bytes()


def _read(path):
    info = path.stat()
    return _read_version(path, info.st_mtime_ns, info.st_size)


def check_manifest(data):
    if not isinstance(data, dict) or set(data) - ENTRIES:
        raise ValueError("unknown UI entry")
    for entry, parts in data.items():
        if not isinstance(parts, list) or len(parts) < 2:
            raise ValueError("empty asset")
        for name in parts:
            if not isinstance(name, str) or not PART.fullmatch(name):
                raise ValueError("invalid UI fragment")
            if entry not in PAGES and Path(name).suffix != Path(entry).suffix:
                raise ValueError("mismatched asset type")
        if len(parts) != len(set(parts)):
            raise ValueError("duplicate UI fragment")
    return data


@lru_cache(maxsize=2)
def _parse(raw):
    return check_manifest(json.loads(raw))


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
