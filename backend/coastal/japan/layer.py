"""일본 쓰나미 구역 지도 레이어."""
from coastal.japan.areas import areas
from coastal.japan.bulletins import tsunami_state

def layer_tsunami(q):
    """레이어 '쓰나미 경보·주의보·예보' — 살아 있는 구역의 해안선(색 = 종류) + 구역마다 예상 높이 표지"""
    st, A, feats = tsunami_state(), areas(), []
    for a in st["areas"]:
        geo = A.get(a["code"])
        if not geo: continue
        props = {k: a[k] for k in ("code", "name", "en", "kcode", "kind", "height", "cond")}
        props.update(arrival=a["arrival"] or "", b=a["height"] or a["kind"].split(" (")[0])
        for line in geo["lines"]: feats.append({"type": "Feature", "properties": props, "geometry": {"type": "LineString", "coordinates": line}})
        if geo.get("label"): feats.append({"type": "Feature", "properties": props, "geometry": {"type": "Point", "coordinates": geo["label"]}})
    out = {"type": "FeatureCollection", "features": feats, "every": 30}
    if st["error"]: out["error"] = st["error"]
    return out
