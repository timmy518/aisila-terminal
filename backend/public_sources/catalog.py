"""Only ship our annotations. Never import arbitrary directories or user URLs."""
from functools import lru_cache
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

ROOT = Path(__file__).parent


def _read(name):
    return json.loads((ROOT / (name + ".json")).read_bytes())


def validate(cards, cases):
    by_id = {card["id"]: card for card in cards}
    if len(by_id) != len(cards) or len({x["id"] for x in cases}) != len(cases):
        raise ValueError("Duplicate source or case")
    for card in cards:
        key, peer = card["id"], card.get("peer")
        if peer and (peer == key or by_id.get(peer, {}).get("peer") != key):
            raise ValueError(f"Invalid paired listing for {key}")
        links = card.get("partners", [])
        if card.get("grade") == "상태 보류" and (peer or links):
            raise ValueError(f"Suspended source cannot recommend actions: {key}")
        if len(set(links)) != len(links) or set(links).intersection((key, peer)):
            raise ValueError(f"Unusable suggestion for {key}")
        if any(n not in by_id or by_id[n]["grade"] == "상태 보류" for n in links):
            raise ValueError(f"Unknown or inactive suggestion for {key}")
    for case in cases:
        ids = case["ids"]
        if not 2 <= len(set(ids)) == len(ids) <= 5 or any(
            k not in by_id or by_id[k]["grade"] == "상태 보류" or by_id[k].get("peer") in ids
            for k in ids
        ):
            raise ValueError(f"Invalid scenario {case['id']}")


def routes(cards):
    """Fixed browser destinations. No query templates or server-side fetching."""
    pins = _read("destinations")
    for url in pins.values():
        parsed = urlsplit(url)
        if (parsed.scheme != "https" or not re.fullmatch(r"[a-z0-9.-]+\.[a-z]{2,}", parsed.netloc)
                or not re.fullmatch(r"/[A-Za-z0-9_./-]*", parsed.path)
                or parsed.geturl() != url or parsed.query or parsed.fragment):
            raise ValueError("Unsafe directory destination")
    return {
        c["id"]: {"url": pins.get(c["id"], pins[c["code"]]), "related": c["id"] not in pins}
        for c in cards if c["grade"] != "상태 보류"
    }


@lru_cache(maxsize=1)
def catalog():
    """One process-local snapshot. Callers must not mutate the result."""
    cards, cases = _read("cards"), _read("cases")
    validate(cards, cases)
    return {
        "as_of": "2026-12-15", "cards": cards, "cases": cases,
        "guides": _read("guides"), "safeguards": _read("safeguards"),
        "links": routes(cards),
    }
