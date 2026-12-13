"""조위 연계 기상특보 자료."""
from coastal.signals.distance import num
from coastal.signals.rules import WX_KINDS


def collect_warnings(wx, errs):
    try:
        from monitoring.warnings import live_kma_warn
        t = live_kma_warn({})
        cols = t.get("cols") or []
        for r in t.get("rows") or []:
            d = dict(zip(cols, r))
            lat, lon = num(d.get("lat")), num(d.get("lon"))
            if d.get("kind") in WX_KINDS and lat is not None and lon is not None: wx.append({"lat": lat, "lon": lon, "name": str(d.get("name") or d.get("kind"))})
    except Exception as e: errs.append("기상특보: " + type(e).__name__)
