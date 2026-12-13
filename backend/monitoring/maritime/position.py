"""선박 위치와 방향 업데이트."""
import time

from monitoring.maritime.trail import extend_trail


def valid_position(meta):
    lat, lon = meta.get("latitude"), meta.get("longitude")
    return (type(lat) in (float, int) and -90 <= lat <= 90 and
            type(lon) in (float, int) and -180 <= lon <= 180)


def apply_position(ship, meta, p, kind):
    if not valid_position(meta):
        return False
    now, cog = time.time(), p.get("Cog") or 0
    ship.update(lat=round(meta["latitude"], 4), lon=round(meta["longitude"], 4), cog=round(cog) if cog < 360 else 0, sog=round(min(p.get("Sog") or 0, 99), 1), t=now)
    if meta.get("ShipName"): ship["name"] = meta["ShipName"].strip()
    if kind == "ExtendedClassBPositionReport":
        if p.get("Type"): ship["type"] = p["Type"]
        if (p.get("Name") or "").strip(): ship["name"] = p["Name"].strip()
    extend_trail(ship, now)
    return True
