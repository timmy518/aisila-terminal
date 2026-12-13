"""국제 조위 관측 일괄 갱신."""
import time

from coastal.failures import problem
from coastal.ioc.baseline import baseline
from coastal.ioc.state import LOCK, STATE
from coastal.ioc.station import station
from coastal.ioc.stations import stations

def refresh():
    try:
        items = stations()
        base = baseline(items).get("p999", {}) if STATE["base_at"] < time.time() - 3600 or not STATE["base"] else STATE["base"].get("p999", {})
        STATE["base_at"] = time.time()
        rows, err = {}, ""
        for st in items:
            r = station(st, base)
            if r["error"]:
                err = r["error"]
            rows[st["code"]] = r
            time.sleep(0.3)
        with LOCK: STATE.update(at=time.time(), rows=rows, error=err if rows and all(x["error"] for x in rows.values()) else ("" if rows else "관측소 목록을 받지 못함"))
    except Exception as e:
        with LOCK: STATE.update(at=time.time(), error=problem(e))
    finally:
        STATE["busy"] = False
