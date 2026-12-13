"""한일 진원 표지와 연결선."""
from seismic.alerts.area import KR_BOX, KR_WEST
from seismic.alerts.matches import pair


def comparison_features(jma, krows):
    feats = []
    for r in jma:
        lon, lat, mag, name, ts, depth, maxi, shindo, prefs, title, en = r
        if not (KR_BOX[0] <= lon <= KR_BOX[2] and KR_BOX[1] <= lat <= KR_BOX[3]): continue
        m = pair(r, krows)
        if not m and lon > KR_WEST: continue
        props = {"b": f"JMA M{mag:g}", "jname": name, "en": en, "jmag": mag, "jdepth": depth if depth is not None else "", "jshindo": f"{shindo} ({prefs})" if prefs else shindo,
                 "ts": ts, "kname": m[1][2] if m else "(한국 기상청 짝 없음)", "kmag": m[1][3] if m else "", "kint": m[1][4] if m else "", "dist": round(m[0]) if m else ""}
        feats.append({"type": "Feature", "properties": props, "geometry": {"type": "Point", "coordinates": [lon, lat]}})
        if m: feats.append({"type": "Feature", "properties": props, "geometry": {"type": "LineString", "coordinates": [[m[1][0], m[1][1]], [lon, lat]]}})
    return feats
