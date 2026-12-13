"""미국 교통 카메라 목록."""
from monitoring.http import fetch


def usa(rows):
    for state, areas in fetch("https://raw.githubusercontent.com/AidanWelch/OpenTrafficCamMap/master/cameras/USA.json", timeout=120).json().items():
        for cams in areas.values():
            for c in cams:
                if c.get("latitude") and c.get("url"): rows.append([round(float(c["longitude"]), 4), round(float(c["latitude"]), 4), c.get("description") or "", "hls" if c.get("format") == "M3U8" else "img", c["url"], f"미국 {state}", "US"])
