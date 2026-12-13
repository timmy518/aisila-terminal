"""런던 교통 카메라 목록."""
from monitoring.http import fetch


def london(rows):
    for c in fetch("https://api.tfl.gov.uk/Place/Type/JamCam", timeout=60).json():
        extra = {p["key"]: p["value"] for p in c.get("additionalProperties") or []}
        if extra.get("imageUrl") and extra.get("available") != "false": rows.append([round(c["lon"], 4), round(c["lat"], 4), c.get("commonName") or "", "img", extra["imageUrl"], "런던 교통국", "GB"])
