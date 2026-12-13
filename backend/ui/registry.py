"""Allowed browser entry points and their ordered source lists."""
import json
import re
from functools import lru_cache
from pathlib import Path

PAGES = frozenset({"terminal.html", "index.html"})
LAB = frozenset({"lab.css", "lab.js", "lab_chart.js", "lab_formula.js", "lab_formula2.js"})
ATLAS = frozenset({"atlas.css", "atlas.js", "atlas_alert.js", "atlas_kma.js", "atlas_quake.js"})
ENTRIES = PAGES | LAB | {"atlas_assets/" + name for name in ATLAS}
PART = re.compile(r"[a-z][a-z0-9_]*(?:/[a-z][a-z0-9_]*)+\.(?:js|css|html)")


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
