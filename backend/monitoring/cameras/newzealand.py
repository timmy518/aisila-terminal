"""뉴질랜드 교통 카메라 목록."""
from monitoring.http import BROWSER, fetch


def newzealand(rows):
    for c in fetch("https://trafficnz.info/service/traffic/rest/4/cameras/all", timeout=60, headers={**BROWSER, "Accept": "application/json"}).json()["response"]["camera"]:
        if c.get("latitude") and c.get("imageUrl") and str(c.get("offline")).lower() != "true":
            rows.append([round(float(c["longitude"]), 4), round(float(c["latitude"]), 4), c.get("description") or c.get("name") or "", "img", "https://trafficnz.info" + c["imageUrl"], "뉴질랜드 교통청", "NZ"])
