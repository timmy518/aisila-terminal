"""교통정보 한도 현황."""
import time

from traffic_kr.clock import kst
from traffic_kr.ledger import _roll
from traffic_kr.limits import API_KO, STOP_AT
from traffic_kr.settings import limit, seed
from traffic_kr.state import LOCK, USE
from traffic_kr.totals import used

def status():
    with LOCK:
        _roll()
        cap, now, s = limit(), time.time(), seed()
        names = sorted(set(USE["api"]) | {k for k in s if k in API_KO}, key=lambda k: list(API_KO).index(k) if k in API_KO else 99)
        apis = {k: {"name": API_KO.get(k, k), "used": used(k), "counted": USE["api"].get(k, 0), "share": round(used(k) / cap, 4),
                    "resting_min": max(0, round((USE["refused_api"].get(k, 0) - now) / 60))} for k in names}
        return {"month": USE["month"], "calls": USE["calls"], "limit": cap, "share": round(max([a["share"] for a in apis.values()] or [0]), 4), "by": dict(USE["by"]), "today": USE["days"].get(kst("%Y-%m-%d"), 0),
                "api": apis, "seed_at": str(s.get("at") or ""), "stop_at": {k: int(v * cap) for k, v in STOP_AT.items()}, "refused_at": USE["refused_at"],
                "resting_min": max(0, round((USE["refused_until"] - now) / 60)), "stopped": dict(USE["stopped"])}
