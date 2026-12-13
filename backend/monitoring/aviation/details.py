"""항공 상세 정보 조립."""
from monitoring.aviation.registration import registration_details
from monitoring.aviation.photos import photo_list
from monitoring.aviation.current_path import current_path
from monitoring.aviation.route_data import route_data
import re


from monitoring.aviation.legs import past_legs
from monitoring.cache import cached

def live_flight(q):
    """항공기 한 대의 기종·등록·운항 구간(adsbdb)과 이번 비행에서 지나온 길(OpenSky). 등록 소유자 이름은 내보내지 않는다."""
    hexid, cs = re.sub(r"[^0-9a-fA-F]", "", q.get("hex", ""))[:6].lower(), re.sub(r"[^A-Za-z0-9]", "", q.get("cs", ""))[:8]
    def past(): return {"flights": [{k: v for k, v in leg.items() if k != "path"} for leg in past_legs(hexid)]}
    out = dict(cached(f"flight:{hexid}:{cs}", 3600, lambda: route_data(hexid, cs)))
    if hexid:
        for field, ttl, fn in (("track", 60, lambda: current_path(hexid)), ("photos", 86400, lambda: photo_list(hexid)), ("detail", 86400, lambda: registration_details(hexid)), ("past", 600, past)):
            try: out[field] = cached(f"{field}:{hexid}", ttl, fn)
            except Exception: pass
    return out
