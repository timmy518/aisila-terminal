"""토스 연결 상태 경로."""
import time

from fastapi import APIRouter

from broker.channels import STREAMS
from broker.config import KEYS, conf
from broker.diagnosis import public_ip
from broker.hours import session_of
from broker.limits import SAFETY
from broker.quota import GROUPS, usage
from broker.state import STATE, TOKEN
from broker.us_state import SESS, SESSION_KO, US, US_REST_EVERY
from broker.usage_report import report_groups

router = APIRouter()

@router.get("/status")
def status():
    now = time.time()
    groups = report_groups(now)
    return {"keys": {k: bool(conf(k)) for k in KEYS}, "key_for": KEYS,
            "token": {"have": bool(TOKEN["value"]), "left_sec": int(max(0, TOKEN["until"] - now)) if TOKEN["value"] else 0, "issued": TOKEN["issued"],
                      "revoked_seen": TOKEN["revoked"], "fail": TOKEN["fail"]},
            "groups": groups, "error": STATE["error"], "public_ip": public_ip(), "safety": SAFETY,
            "streams": {kind: {**{k: S[k] for k in ("state", "codes", "subscribed", "msgs", "trades", "connects", "error")}, "rejected": len(S["rejected"]),
                               "last_trade_sec": round(now - S["last_trade"]) if S["last_trade"] else None} for kind, S in STREAMS.items()},
            "us": {**{k: US[k] for k in ("mode", "src", "polls", "rows", "ws_syms", "rest_syms", "missing", "error")}, "session": SESSION_KO.get(session_of() or "", ""),
                   "rest_every": US_REST_EVERY * (2 if usage("MARKET_DATA") > 0.5 else 1), "cal_error": SESS["error"],
                   "day_windows": [time.strftime("%m-%d %H:%M", time.gmtime(a + 9 * 3600)) + "~" + time.strftime("%H:%M", time.gmtime(b + 9 * 3600)) for a, b, name in SESS["windows"] if name == "dayMarket"]},
            "usage": {name: round(usage(name), 3) for name in GROUPS}}
