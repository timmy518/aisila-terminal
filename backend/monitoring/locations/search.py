"""관제 장소 검색."""
from monitoring.cache import cached
from monitoring.http import fetch

def live_search(q):
    """지명 찾기 (photon, OpenStreetMap 자료)."""
    text = q.get("q", "").strip()[:60]
    if len(text) < 2: return {"rows": []}
    def make():
        rows = []
        for f in fetch("https://photon.komoot.io/api/", params={"q": text, "limit": 7}, timeout=15).json().get("features") or []:
            p = f["properties"]
            rows.append({"name": p.get("name") or "", "note": ", ".join(x for x in (p.get("city"), p.get("state"), p.get("country")) if x and x != p.get("name")), "lon": f["geometry"]["coordinates"][0], "lat": f["geometry"]["coordinates"][1], "kind": p.get("osm_value") or ""})
        return {"rows": rows}
    return cached("search:" + text.lower(), 3600, make)
