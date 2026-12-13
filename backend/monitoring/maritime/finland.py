"""핀란드 선박 자료."""
import time

from monitoring.cache import cached
from monitoring.http import BROWSER, fetch
from monitoring.maritime.types import ship_kind

def _finland_ships():
    head = {**BROWSER, "Digitraffic-User": "AISiLa-terminal"}
    names = cached("ships_fi_names", 6 * 3600, lambda: {v["mmsi"]: (v.get("name") or "", v.get("shipType") or 0, v.get("destination") or "") for v in fetch("https://meri.digitraffic.fi/api/ais/v1/vessels", timeout=60, headers=head).json()})
    rows, now = [], time.time()
    for f in fetch("https://meri.digitraffic.fi/api/ais/v1/locations", timeout=40, headers=head).json()["features"]:
        p, at, known = f["properties"], f["geometry"]["coordinates"], names.get(f.get("mmsi") or f["properties"].get("mmsi")) or ("", 0, "")
        seen = (p.get("timestampExternal") or 0) / 1000
        if now - seen < 3600: rows.append([round(at[0], 4), round(at[1], 4), round(p.get("cog") or 0), round(p.get("sog") or 0, 1), known[0], known[1], f.get("mmsi") or p.get("mmsi"), known[2], int(seen), ship_kind(known[1]), ""])
    return rows
