"""일본 지진별 국내 영향 짝짓기."""
from seismic.alerts.distance import km


def attach_impact(body, krows):
    foreign = [k for k in krows if k[5] == "국외"]
    cols = list(body.get("cols") or []) + ["kr"]
    rows = []
    for r in body.get("rows") or []:
        lon, lat, ts = r[0], r[1], r[4]
        hit = min(((abs(k[7] - ts), k) for k in foreign if k[7] is not None and abs(k[7] - ts) <= 300 and km((lat, lon), (k[1], k[0])) <= 300), default=None, key=lambda x: x[0])
        k = hit[1] if hit else None
        rows.append(list(r) + [(f"규모 {k[3]:g}" + ((f" · 국내 {k[4]}" if "진도" in k[4] else f" · 국내 진도 {k[4]}") if k[4] else "") + (f" · {k[6]}" if k[6] else "")) if k else ""])
    return cols, rows
