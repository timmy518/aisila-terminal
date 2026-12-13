"""항공 상세 정보 조립."""
from monitoring.aviation.photos import photo_list
from monitoring.aviation.current_path import current_path
from monitoring.aviation.route_data import route_data
import re

import requests

from monitoring.aviation.legs import past_legs
from monitoring.cache import cached
from monitoring.http import BROWSER

def live_flight(q):
    """항공기 한 대의 기종·등록·운항 구간(adsbdb)과 이번 비행에서 지나온 길(OpenSky). 등록 소유자 이름은 내보내지 않는다."""
    hexid, cs = re.sub(r"[^0-9a-fA-F]", "", q.get("hex", ""))[:6].lower(), re.sub(r"[^A-Za-z0-9]", "", q.get("cs", ""))[:8]
    def detail():  # hexdb.io의 공개 API: 제작사·기종·등록·운항사 부호 (소유자 이름은 싣지 않는다)
        res = requests.get(f"https://hexdb.io/api/v1/aircraft/{hexid}", headers=BROWSER, timeout=15)
        d = res.json() if res.status_code == 200 else {}
        return {"maker": d.get("Manufacturer"), "type": d.get("Type"), "code": d.get("ICAOTypeCode"), "reg": d.get("Registration"), "operator": d.get("OperatorFlagCode")}
    def past(): return {"flights": [{k: v for k, v in leg.items() if k != "path"} for leg in past_legs(hexid)]}
    out = dict(cached(f"flight:{hexid}:{cs}", 3600, lambda: route_data(hexid, cs)))
    if hexid:
        for field, ttl, fn in (("track", 60, lambda: current_path(hexid)), ("photos", 86400, lambda: photo_list(hexid)), ("detail", 86400, detail), ("past", 600, past)):
            try: out[field] = cached(f"{field}:{hexid}", ttl, fn)
            except Exception: pass
    return out
