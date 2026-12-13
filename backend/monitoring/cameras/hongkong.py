"""홍콩 교통 카메라 목록."""
import re

from monitoring.http import fetch


def hongkong(rows):
    for m in re.finditer(r"<image>(.*?)</image>", fetch("https://static.data.gov.hk/td/traffic-snapshot-images/code/Traffic_Camera_Locations_En.xml", timeout=60).content.decode("utf-8", "replace"), re.S):
        get = lambda tag: (re.search(f"<{tag}>(.*?)</{tag}>", m.group(1), re.S) or [None, ""])[1].strip()
        if get("latitude") and get("url"): rows.append([round(float(get("longitude")), 4), round(float(get("latitude")), 4), get("description"), "img", get("url"), "홍콩 운수서", "HK"])
