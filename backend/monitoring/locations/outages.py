"""지역별 인터넷 장애 요약."""
import time

from monitoring.cache import cached
from monitoring.datasets.storage import read_set
from monitoring.http import fetch
from monitoring.records import table

def live_outages(q):
    """나라별 인터넷 장애 (IODA, 지난 24시간)."""
    def make():
        now, land = int(time.time()), {r[0]: r for r in read_set("countries")["rows"]}
        rows = []
        for d in fetch(f"https://api.ioda.inetintel.cc.gatech.edu/v2/outages/summary?entityType=country&from={now - 86400}&until={now}&limit=40", timeout=40).json().get("data") or []:
            c = land.get((d.get("entity") or {}).get("code"))
            if c: rows.append([c[4], c[5], c[2], c[0], d.get("event_cnt") or 0, round((d.get("scores") or {}).get("overall") or 0)])
        return table(["lon", "lat", "name", "iso", "events", "score"], rows)
    return cached("outages", 900, make)
