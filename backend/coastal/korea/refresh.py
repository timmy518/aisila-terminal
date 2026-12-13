"""국내 조위 관측 일괄 갱신."""
import time

from coastal.korea.baseline import baseline
from coastal.korea.state import LOCK, STATE
from coastal.korea.station import station
from coastal.korea.stations import STATIONS

def refresh():
    try:
        base = baseline().get("p999", {}) if STATE["base_at"] < time.time() - 3600 or not STATE["base"] else STATE["base"].get("p999", {})
        STATE["base_at"] = time.time()
        rows, err = {}, ""
        for code, (name, lon, lat) in STATIONS.items():
            r = station(code, name, lon, lat, base)
            if r["error"]:
                err = r["error"]
            rows[code] = r
            time.sleep(0.3)
        with LOCK: STATE.update(at=time.time(), rows=rows, error=err if all(x["error"] for x in rows.values()) else "")
    finally:
        STATE["busy"] = False
