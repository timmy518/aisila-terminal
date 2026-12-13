"""관제 지역별 화제."""
import threading
import time

from monitoring.cache import MEM
from monitoring.datasets.storage import read_set
from monitoring.records import table
from monitoring.topics.trends import trends

# ================================================================ 화제 · 나라 · 인물
TREND_GEOS = ["KR", "US", "JP", "GB", "DE", "FR", "IT", "ES", "RU", "IN", "BR", "CA", "AU", "MX", "ID", "TR", "SA", "AE", "IL", "UA", "PL", "NL", "SE", "CH", "TW", "HK", "SG", "TH", "VN", "PH", "MY", "EG", "ZA", "NG", "AR", "CL", "CO", "PK", "IR", "IQ"]
TRENDS = {"thread": None}


def _trends_fill():
    for geo in TREND_GEOS:
        try: trends(geo)
        except Exception: pass
        time.sleep(1.5)
    TRENDS["thread"] = None


def live_trends(q):
    """나라별 인기 검색어 1위를 지도에 올린다. 처음에는 뒤에서 나라를 하나씩 받아 채운다."""
    if not TRENDS["thread"] and any(f"trends:{g}" not in MEM or time.time() - MEM[f"trends:{g}"][0] > 1800 for g in TREND_GEOS):
        TRENDS["thread"] = threading.Thread(target=_trends_fill, daemon=True)
        TRENDS["thread"].start()
    land, rows = {r[0]: r for r in read_set("countries")["rows"]}, []
    for geo in TREND_GEOS:
        hit, c = MEM.get(f"trends:{geo}"), land.get(geo)
        if hit and hit[1] and c: rows.append([c[4], c[5], hit[1][0]["term"], c[2], geo, " · ".join(t["term"] for t in hit[1][1:5]), hit[1][0].get("traffic") or ""])
    return table(["lon", "lat", "name", "country", "iso", "more", "traffic"], rows, loading=bool(TRENDS["thread"]))
