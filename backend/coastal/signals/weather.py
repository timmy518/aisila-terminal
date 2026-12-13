"""조위 관측소 주변 특보 표시."""
from coastal.signals.cache import refresh
from coastal.signals.distance import km
from coastal.signals.rules import WX_KM

def weather(lat, lon):
    """관측소 80km 안의 풍랑·강풍 특보 — '동해중부안쪽먼바다 풍랑주의보 (35km)' 꼴, 없으면 ''"""
    c = refresh()
    near = sorted((km(lat, lon, w["lat"], w["lon"]), w["name"]) for w in c["wx"])
    near = [(d, n) for d, n in near if d <= WX_KM]
    if not near: return ""
    out = " · ".join(n + " (" + format(d, ".0f") + "km)" for d, n in near[:2])
    return out + ((" 외 " + str(len(near) - 2) + "곳") if len(near) > 2 else "")
