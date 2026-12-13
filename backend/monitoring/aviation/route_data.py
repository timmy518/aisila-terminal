"""노선과 항공 정보 조회."""
import requests

from monitoring.http import BROWSER


def route_data(hexid, cs):
    out = {}
    for kind, value in (("aircraft", hexid), ("callsign", cs)):
        if not value: continue
        try: res = requests.get(f"https://api.adsbdb.com/v0/{kind}/{value}", headers=BROWSER, timeout=15)
        except Exception: continue
        body = (res.json().get("response") or {}) if res.status_code == 200 else {}
        if kind == "aircraft" and isinstance(body, dict) and body.get("aircraft"):
            a = body["aircraft"]; out["plane"] = {k: a.get(k) for k in ("type", "icao_type", "manufacturer", "registration", "registered_owner_country_name", "url_photo_thumbnail", "url_photo")}
        if kind == "callsign" and isinstance(body, dict) and body.get("flightroute"):
            r = body["flightroute"]; port = lambda a: {k: (a or {}).get(k) for k in ("iata_code", "name", "municipality", "country_name", "latitude", "longitude")}
            out["route"] = {"airline": (r.get("airline") or {}).get("name"), "from": port(r.get("origin")), "to": port(r.get("destination"))}
    return out
