"""기상청 사용량 표시."""
from weather_kr.counters import USE, USE_LOCK
from weather_kr.hooks import conf
from weather_kr.ledger import _roll
from weather_kr.quota_policy import LAB, LIMIT, STOP

def usage():
    with USE_LOCK:
        _roll()
        return {"day": USE["day"], "calls": USE["calls"], "bytes": USE["bytes"], "lab_calls": USE["lab_calls"], "lab_bytes": USE["lab_bytes"], "refused": USE["refused"], "limit": LIMIT, "stop": STOP, "lab": LAB,
                "stopped": USE["calls"] >= STOP["calls"] or USE["bytes"] >= STOP["bytes"], "by": dict(sorted(USE["by"].items(), key=lambda kv: -kv[1][0])), "last_error": USE["last_error"], "key": bool(conf("kma_key"))}
