"""심해 부표별 자료 상태."""
import time

from coastal.buoys.events import dart_eval
from coastal.buoys.read import dart_one
from coastal.buoys.stations import STALE_H


def station(sid, lat, lon, name):
    r = {"id": sid, "lat": lat, "lon": lon, "name": name, "mode": "stale", "ts": None, "h": None, "dev": None, "since": None, "error": ""}
    try:
        ev = dart_eval(dart_one(sid))
        if ev:
            r.update(ts=ev[0], mode=ev[1], h=round(ev[2], 3), dev=ev[3], since=ev[4])
            if time.time() - ev[0] > STALE_H * 3600: r.update(mode="stale", dev=None)  # 끊긴 부표의 편차는 뜻이 없다
    except Exception as e:
        r["error"] = str(e) if isinstance(e, RuntimeError) else type(e).__name__  # 예: HTTP 404 (부표가 떠내려가 파일이 없어짐)
    return r
