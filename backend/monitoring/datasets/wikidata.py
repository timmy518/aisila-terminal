"""위키데이터 질의와 위치 형식."""
import re

import requests

from monitoring.http import POLITE

def sparql(query):
    res = requests.get("https://query.wikidata.org/sparql", params={"format": "json", "query": query}, headers=POLITE, timeout=120)
    res.raise_for_status()
    return [{k: v["value"] for k, v in b.items()} for b in res.json()["results"]["bindings"]]


def _point(wkt):
    m = re.match(r"Point\(([-\d.]+) ([-\d.]+)\)", wkt or "")
    return (round(float(m.group(1)), 4), round(float(m.group(2)), 4)) if m else None
