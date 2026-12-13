"""NASA 자연 현상 지도."""
from monitoring.cache import cached
from monitoring.http import fetch
from monitoring.records import stamp, table

EONET_KO = {"wildfires": "산불", "volcanoes": "화산", "severeStorms": "폭풍", "seaLakeIce": "빙산·해빙", "floods": "홍수", "drought": "가뭄", "dustHaze": "먼지·연무", "landslides": "산사태", "earthquakes": "지진",
            "manmade": "인재", "snow": "폭설", "tempExtremes": "이상 기온", "waterColor": "수색 변화"}


def live_eonet(q):
    def make():
        rows = []
        for e in fetch("https://eonet.gsfc.nasa.gov/api/v3/events?status=open&days=30", timeout=40).json().get("events") or []:
            at = next((g for g in reversed(e.get("geometry") or []) if g.get("type") == "Point"), None)
            cat = ((e.get("categories") or [{}])[0]).get("id") or ""
            if at: rows.append([round(at["coordinates"][0], 3), round(at["coordinates"][1], 3), e.get("title") or "", EONET_KO.get(cat, cat), stamp((at.get("date") or "")[:19], "%Y-%m-%dT%H:%M:%S"), e.get("link") or ""])
        return table(["lon", "lat", "name", "kind", "ts", "link"], rows)
    return cached("eonet", 1800, make)
