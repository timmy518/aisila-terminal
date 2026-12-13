"""도시와 수도 사전."""
from monitoring.datasets.countries import NE
from monitoring.http import fetch
from monitoring.records import table

def build_places():
    """뉴스 제목에서 지명을 찾을 때 쓰는 도시 사전: 수도와 인구 50만 이상."""
    rows = []
    for f in fetch(NE + "ne_10m_populated_places.geojson", timeout=120).json()["features"]:
        p = f["properties"]
        if p.get("ADM0CAP") == 1 or (p.get("POP_MAX") or 0) >= 500000:
            rows.append([round(p["LONGITUDE"], 3), round(p["LATITUDE"], 3), p.get("NAME_EN") or p["NAME"], p.get("NAME_KO") or "", p.get("ISO_A2") or "", int(p.get("POP_MAX") or 0), 1 if p.get("ADM0CAP") == 1 else 0])
    return table(["lon", "lat", "en", "ko", "iso", "pop", "cap"], rows)
