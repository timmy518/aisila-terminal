"""Windy 카메라 자료."""
from monitoring.cache import cached
from monitoring.config import conf
from monitoring.http import BROWSER, fetch
from monitoring.records import num, table

def live_cams_windy(q):
    """보고 있는 곳 둘레의 웹캠 (Windy). 무료 열쇠(windy_webcams_key)가 있어야 한다. 그림 주소는 15분만 살아 있다."""
    key, cols = conf("windy_webcams_key"), ["lon", "lat", "name", "kind", "url", "src", "iso", "page"]
    if not key: return table(cols, [], need="windy_webcams_key")
    lat, lon, r = round(num(q.get("lat"), 37.5), 1), round(num(q.get("lon"), 127.0), 1), int(min(250, max(10, num(q.get("r"), 100))))
    def make():
        body = fetch("https://api.windy.com/webcams/api/v3/webcams", timeout=30, headers={**BROWSER, "x-windy-api-key": key}, params={"nearby": f"{lat},{lon},{r}", "include": "images,location,urls", "limit": 50}).json()
        rows = []
        for w in body.get("webcams") or []:
            at, img = w.get("location") or {}, ((w.get("images") or {}).get("current") or {})
            if at.get("latitude") is not None: rows.append([round(at["longitude"], 4), round(at["latitude"], 4), w.get("title") or "", "img", img.get("preview") or img.get("thumbnail") or "", "Windy 웹캠", at.get("country_code") or "", (w.get("urls") or {}).get("detail") or ""])
        return table(cols, rows)
    return cached(f"cams_windy:{lat}:{lon}:{r}", 600, make)
