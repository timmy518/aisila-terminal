"""조위 연계 미국지질조사국 자료."""
from coastal.signals.distance import num


def collect_usgs(quakes, errs):
    try:
        from monitoring.usgs import live_quakes
        t = live_quakes({})
        cols = t.get("cols") or []
        for r in t.get("rows") or []:
            d = dict(zip(cols, r))
            lat, lon, mag = num(d.get("lat")), num(d.get("lon")), num(d.get("mag"))
            if lat is None or lon is None or mag is None: continue
            quakes.append({"src": "USGS", "lat": lat, "lon": lon, "mag": mag, "depth": num(d.get("depth")), "ts": int(num(d.get("ts")) or 0), "name": str(d.get("name") or "")})
    except Exception as e: errs.append("USGS 지진 목록: " + type(e).__name__)
