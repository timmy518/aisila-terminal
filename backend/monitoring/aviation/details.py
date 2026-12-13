"""항공 상세 정보 조립."""
import re

import requests

from monitoring.aviation.auth import _token
from monitoring.aviation.legs import past_legs
from monitoring.cache import cached
from monitoring.http import BROWSER

def live_flight(q):
    """항공기 한 대의 기종·등록·운항 구간(adsbdb)과 이번 비행에서 지나온 길(OpenSky). 등록 소유자 이름은 내보내지 않는다."""
    hexid, cs = re.sub(r"[^0-9a-fA-F]", "", q.get("hex", ""))[:6].lower(), re.sub(r"[^A-Za-z0-9]", "", q.get("cs", ""))[:8]
    def make():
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
    def path():
        token = _token()
        res = requests.get("https://opensky-network.org/api/tracks/all", params={"icao24": hexid, "time": 0}, headers={**BROWSER, "Authorization": f"Bearer {token}"} if token else BROWSER, timeout=15)
        return [[round(p[2], 4), round(p[1], 4)] for p in (res.json().get("path") or []) if p[1] is not None and p[2] is not None][-600:] if res.status_code == 200 else []
    def photos():  # airport-data.com의 공개 API: 사진 축소판과 찍은 사람, 원본 쪽 주소
        res = requests.get("https://airport-data.com/api/ac_thumb.json", params={"m": hexid.upper(), "n": 6}, headers=BROWSER, timeout=15)
        return [{"img": d.get("image"), "link": d.get("link"), "by": d.get("photographer")} for d in (res.json().get("data") or []) if d.get("image")] if res.status_code == 200 else []
    def detail():  # hexdb.io의 공개 API: 제작사·기종·등록·운항사 부호 (소유자 이름은 싣지 않는다)
        res = requests.get(f"https://hexdb.io/api/v1/aircraft/{hexid}", headers=BROWSER, timeout=15)
        d = res.json() if res.status_code == 200 else {}
        return {"maker": d.get("Manufacturer"), "type": d.get("Type"), "code": d.get("ICAOTypeCode"), "reg": d.get("Registration"), "operator": d.get("OperatorFlagCode")}
    def past(): return {"flights": [{k: v for k, v in leg.items() if k != "path"} for leg in past_legs(hexid)]}
    out = dict(cached(f"flight:{hexid}:{cs}", 3600, make))
    if hexid:
        for field, ttl, fn in (("track", 60, path), ("photos", 86400, photos), ("detail", 86400, detail), ("past", 600, past)):
            try: out[field] = cached(f"{field}:{hexid}", ttl, fn)
            except Exception: pass
    return out
