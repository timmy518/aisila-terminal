"""심해 부표 자료 갱신 주기."""
import time

from coastal.buoys.station import station
from coastal.buoys.stations import DART
from coastal.japan.state import LOCK

DART_CACHE = {"at": 0.0, "rows": None}


def dart_state():
    with LOCK:
        rows = DART_CACHE["rows"]
        fresh = 60 if rows and any(r["mode"] == "event" for r in rows) else 300
        if rows is not None and time.time() - DART_CACHE["at"] < fresh: return rows
    out = []
    for sid, (lat, lon, name) in DART.items():
        r = station(sid, lat, lon, name)
        out.append(r)
        time.sleep(0.3)  # 한 줄로 천천히
    with LOCK: DART_CACHE.update(at=time.time(), rows=out)
    return out
