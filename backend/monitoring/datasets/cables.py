"""케이블·육양점 자료."""
from monitoring.http import fetch
from monitoring.records import table

def build_cables():
    # 게시용에서는 웹 지도 내부 자료를 수집하지 않습니다.
    return {"type": "FeatureCollection", "features": []}
    # def trim(c): return [round(c[0], 2), round(c[1], 2)] if isinstance(c[0], (int, float)) else [trim(x) for x in c]
    # body = fetch("https://www.submarinecablemap.com/api/v3/cable/cable-geo.json", timeout=120).json()
    # return {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {"name": f["properties"].get("name") or "", "id": f["properties"].get("id") or "", "color": f["properties"].get("color") or "#00bfff"},
    #                                                    "geometry": {"type": f["geometry"]["type"], "coordinates": trim(f["geometry"]["coordinates"])}} for f in body["features"] if f.get("geometry")]}


def build_landing():
    # 게시용에서는 웹 지도 내부 자료를 수집하지 않습니다.
    return table(["lon", "lat", "name"], [])
    # body = fetch("https://www.submarinecablemap.com/api/v3/landing-point/landing-point-geo.json", timeout=120).json()
    # return table(["lon", "lat", "name"], [[round(f["geometry"]["coordinates"][0], 3), round(f["geometry"]["coordinates"][1], 3), f["properties"].get("name") or ""] for f in body["features"] if f.get("geometry")])
