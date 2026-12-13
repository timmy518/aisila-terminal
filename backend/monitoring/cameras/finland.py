"""핀란드 교통 카메라 목록."""
from monitoring.http import BROWSER, fetch


def finland(rows):
    for f in fetch("https://tie.digitraffic.fi/api/weathercam/v1/stations", timeout=60, headers={**BROWSER, "Digitraffic-User": "AISiLa-terminal"}).json()["features"]:
        preset = next((p["id"] for p in f["properties"].get("presets") or [] if p.get("inCollection")), None)
        if preset: rows.append([round(f["geometry"]["coordinates"][0], 4), round(f["geometry"]["coordinates"][1], 4), f["properties"].get("name") or "", "img", f"https://weathercam.digitraffic.fi/{preset}.jpg", "핀란드 교통청", "FI"])
