"""한반도 주변 한일 진원 짝짓기."""
from seismic.alerts.distance import km

def pair(jrow, krows):
    lon, lat, ts = jrow[0], jrow[1], jrow[4]
    best = None
    for k in krows:
        if k[7] is None or abs(k[7] - ts) > 180: continue
        d = km((lat, lon), (k[1], k[0]))
        if d <= 150 and (best is None or d < best[0]): best = (d, k)
    return best
