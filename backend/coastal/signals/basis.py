"""조위 관측소별 근거 선택."""
import time

from coastal.signals.cache import refresh
from coastal.signals.distance import km
from coastal.signals.rules import DEPTH_MAX, WINDOW_S, reach

def basis(lat, lon, now=None):
    """이 자리(관측소)에 쓰나미 근거가 있으면 한 줄 설명, 없으면 ''"""
    c = refresh()
    now = now or time.time()
    if c["official"]: return c["official"]
    best = None
    for q in c["quakes"]:
        if q["ts"] <= 0 or now - q["ts"] > WINDOW_S or q["ts"] - now > 600: continue
        if q["depth"] is not None and q["depth"] >= DEPTH_MAX: continue
        d = reach(q["mag"])
        if d is not None and d < 0: continue
        dist = km(lat, lon, q["lat"], q["lon"])
        if d is not None and dist > d: continue
        if best is None or q["mag"] > best[0]["mag"]: best = (q, dist)
    if not best: return ""
    q, dist = best
    mins = max(0, int((now - q["ts"]) / 60))
    ago = (str(mins) + "분 전") if mins < 60 else (format(mins / 60.0, ".1f") + "시간 전")
    return q["src"] + " 규모 " + format(q["mag"], ".1f") + " " + q["name"] + " · " + format(dist, ",.0f") + "km · " + ago
