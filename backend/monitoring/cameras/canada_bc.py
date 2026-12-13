"""캐나다 BC 교통 카메라 목록."""
from monitoring.http import fetch


def canada_bc(rows):
    body = fetch("https://www.drivebc.ca/api/webcams/", timeout=60).json()
    for c in body if isinstance(body, list) else body.get("webcams") or body.get("results") or []:
        at = (c.get("location") or {}).get("coordinates")
        if at and (c.get("links") or {}).get("imageDisplay") and c.get("should_appear", True):
            rows.append([round(at[0], 4), round(at[1], 4), c.get("caption") or c.get("name") or "", "img", "https://www.drivebc.ca" + c["links"]["imageDisplay"].split("?")[0], "캐나다 BC주", "CA"])
