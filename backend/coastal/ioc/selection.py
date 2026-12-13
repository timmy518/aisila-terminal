"""국제 조위 관측소 선택."""
from datetime import datetime, timezone

from coastal.ioc.labels import COUNTRY_KO, NAME_KO
from coastal.ioc.rules import BOX, LIST_FRESH_H, MAX_RATE


def select_stations(raw):
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    items = []
    for x in raw if isinstance(raw, list) else []:
        lon, lat = x.get("Lon"), x.get("Lat")
        if lon is None or lat is None or not (BOX[0] <= lon <= BOX[2] and BOX[1] <= lat <= BOX[3]): continue
        if (x.get("rate") or 99) > MAX_RATE or x.get("sensor") in ("prt", "prte") or x.get("status") != 1: continue
        try: age = (now - datetime.strptime(str(x.get("lasttime") or "")[:19], "%Y-%m-%d %H:%M:%S")).total_seconds() / 3600
        except ValueError: continue
        if age > LIST_FRESH_H: continue
        code = x["Code"]
        items.append({"code": code, "name": NAME_KO.get(code, x.get("Location") or code), "en": x.get("Location") or "", "country": COUNTRY_KO.get(x.get("countryname"), x.get("countryname") or ""),
                      "lon": round(float(lon), 4), "lat": round(float(lat), 4), "sensor": x.get("sensor") or "", "rate": x.get("rate")})
    return items
