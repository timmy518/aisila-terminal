"""미국 지질조사국 지진 목록."""
from monitoring.cache import cached
from monitoring.http import fetch
from monitoring.records import table

# ================================================================ 재난·환경
def live_quakes(q):
    def make():
        rows = [[round(f["geometry"]["coordinates"][0], 3), round(f["geometry"]["coordinates"][1], 3), f["properties"].get("mag") or 0, f["properties"].get("place") or "", int((f["properties"].get("time") or 0) / 1000),
                 f["properties"].get("url") or "", round(f["geometry"]["coordinates"][2] or 0), f["properties"].get("tsunami") or 0]
                for f in fetch("https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/2.5_day.geojson").json()["features"]]
        return table(["lon", "lat", "mag", "name", "ts", "link", "depth", "tsunami"], rows)
    return cached("quakes", 300, make)
