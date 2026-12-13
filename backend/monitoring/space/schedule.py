"""우주 발사 일정 목록."""
from monitoring.cache import cached
from monitoring.http import fetch
from monitoring.records import num, stamp, table

def live_launches(q):
    def make():
        rows = []
        for r in fetch("https://ll.thespacedevs.com/2.2.0/launch/upcoming/?limit=25", timeout=40).json().get("results") or []:
            pad = r.get("pad") or {}
            if num(pad.get("latitude")) is None: continue
            rows.append([round(float(pad["longitude"]), 3), round(float(pad["latitude"]), 3), r.get("name") or "", (r.get("status") or {}).get("name") or "", stamp((r.get("net") or "")[:19], "%Y-%m-%dT%H:%M:%S"),
                         (pad.get("location") or {}).get("name") or pad.get("name") or "", (r.get("launch_service_provider") or {}).get("name") or "", ((r.get("mission") or {}).get("description") or "")[:300]])
        return table(["lon", "lat", "name", "status", "ts", "place", "who", "text"], rows)
    return cached("launches", 3600, make)
