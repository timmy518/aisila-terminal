"""교통 카메라 자료 조립."""
import re

from monitoring.http import BROWSER, fetch
from monitoring.records import table

def build_cams():
    """기관이 공개한 교통·도로 카메라. kind: img(정지 영상 주소) / hls(영상 주소). 출처를 늘리려면 여기에 묶음을 하나 더한다."""
    rows, errors = [], []
    def source(name, fn):
        try: before = len(rows); fn(); print(f"[atlas] 카메라 {name}: {len(rows) - before}대")
        except Exception as e: errors.append(f"{name} {type(e).__name__}")
    def usa():
        for state, areas in fetch("https://raw.githubusercontent.com/AidanWelch/OpenTrafficCamMap/master/cameras/USA.json", timeout=120).json().items():
            for cams in areas.values():
                for c in cams:
                    if c.get("latitude") and c.get("url"): rows.append([round(float(c["longitude"]), 4), round(float(c["latitude"]), 4), c.get("description") or "", "hls" if c.get("format") == "M3U8" else "img", c["url"], f"미국 {state}", "US"])
    def london():
        for c in fetch("https://api.tfl.gov.uk/Place/Type/JamCam", timeout=60).json():
            extra = {p["key"]: p["value"] for p in c.get("additionalProperties") or []}
            if extra.get("imageUrl") and extra.get("available") != "false": rows.append([round(c["lon"], 4), round(c["lat"], 4), c.get("commonName") or "", "img", extra["imageUrl"], "런던 교통국", "GB"])
    def finland():
        for f in fetch("https://tie.digitraffic.fi/api/weathercam/v1/stations", timeout=60, headers={**BROWSER, "Digitraffic-User": "AISiLa-terminal"}).json()["features"]:
            preset = next((p["id"] for p in f["properties"].get("presets") or [] if p.get("inCollection")), None)
            if preset: rows.append([round(f["geometry"]["coordinates"][0], 4), round(f["geometry"]["coordinates"][1], 4), f["properties"].get("name") or "", "img", f"https://weathercam.digitraffic.fi/{preset}.jpg", "핀란드 교통청", "FI"])
    def hongkong():
        for m in re.finditer(r"<image>(.*?)</image>", fetch("https://static.data.gov.hk/td/traffic-snapshot-images/code/Traffic_Camera_Locations_En.xml", timeout=60).content.decode("utf-8", "replace"), re.S):
            get = lambda tag: (re.search(f"<{tag}>(.*?)</{tag}>", m.group(1), re.S) or [None, ""])[1].strip()
            if get("latitude") and get("url"): rows.append([round(float(get("longitude")), 4), round(float(get("latitude")), 4), get("description"), "img", get("url"), "홍콩 운수서", "HK"])
    def newzealand():
        for c in fetch("https://trafficnz.info/service/traffic/rest/4/cameras/all", timeout=60, headers={**BROWSER, "Accept": "application/json"}).json()["response"]["camera"]:
            if c.get("latitude") and c.get("imageUrl") and str(c.get("offline")).lower() != "true":
                rows.append([round(float(c["longitude"]), 4), round(float(c["latitude"]), 4), c.get("description") or c.get("name") or "", "img", "https://trafficnz.info" + c["imageUrl"], "뉴질랜드 교통청", "NZ"])
    def iceland():
        for c in fetch("https://gagnaveita.vegagerdin.is/api/vefmyndavelar2014_1", timeout=60).json():
            if c.get("Breidd") and c.get("Slod"): rows.append([round(c["Lengd"], 4), round(c["Breidd"], 4), c.get("Skyring") or c.get("Myndavel") or "", "img", c["Slod"], "아이슬란드 도로청", "IS"])
    def canada_bc():
        body = fetch("https://www.drivebc.ca/api/webcams/", timeout=60).json()
        for c in body if isinstance(body, list) else body.get("webcams") or body.get("results") or []:
            at = (c.get("location") or {}).get("coordinates")
            if at and (c.get("links") or {}).get("imageDisplay") and c.get("should_appear", True):
                rows.append([round(at[0], 4), round(at[1], 4), c.get("caption") or c.get("name") or "", "img", "https://www.drivebc.ca" + c["links"]["imageDisplay"].split("?")[0], "캐나다 BC주", "CA"])
    def spain():
        text = fetch("https://nap.dgt.es/datex2/v3/dgt/DevicePublication/camaras_datex2_v36.xml", timeout=120).content.decode("utf-8", "replace")
        for m in re.finditer(r"<(?:\w+:)?device\b.*?</(?:\w+:)?device>", text, re.S):
            get = lambda tag: (re.search(rf"<(?:\w+:)?{tag}>([^<]+)<", m.group(0)) or [None, ""])[1].strip()
            if get("latitude") and get("deviceUrl"):
                rows.append([round(float(get("longitude")), 4), round(float(get("latitude")), 4), " ".join(x for x in (get("roadName"), get("roadDestination")) if x) or "DGT", "img", get("deviceUrl"), "스페인 교통총국", "ES"])
    for name, fn in (("미국", usa), ("런던", london), ("핀란드", finland), ("홍콩", hongkong), ("뉴질랜드", newzealand), ("아이슬란드", iceland), ("캐나다 BC", canada_bc), ("스페인", spain)): source(name, fn)
    if not rows: raise RuntimeError("카메라 목록을 하나도 받지 못함: " + ", ".join(errors))
    return table(["lon", "lat", "name", "kind", "url", "src", "iso"], rows, errors=errors)
