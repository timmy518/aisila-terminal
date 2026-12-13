"""스페인 교통 카메라 목록."""
import re

from monitoring.http import fetch


def spain(rows):
    text = fetch("https://nap.dgt.es/datex2/v3/dgt/DevicePublication/camaras_datex2_v36.xml", timeout=120).content.decode("utf-8", "replace")
    for m in re.finditer(r"<(?:\w+:)?device\b.*?</(?:\w+:)?device>", text, re.S):
        get = lambda tag: (re.search(rf"<(?:\w+:)?{tag}>([^<]+)<", m.group(0)) or [None, ""])[1].strip()
        if get("latitude") and get("deviceUrl"):
            rows.append([round(float(get("longitude")), 4), round(float(get("latitude")), 4), " ".join(x for x in (get("roadName"), get("roadDestination")) if x) or "DGT", "img", get("deviceUrl"), "스페인 교통총국", "ES"])
