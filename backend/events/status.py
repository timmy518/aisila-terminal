"""경제 일정 상태 보고."""
from events.refresh import CAL
from events.supplement import _extra_status


def calendar_status(now):
    status = {}
    status["달력"] = {"age_sec": round(now - CAL["ts"]) if CAL["ts"] else None, "loading": CAL["busy"],
                    "days": {kind: len(CAL[kind]) for kind in ("econ", "earn", "div")}, "splits": len(CAL["splits"]), "massive": _extra_status(now)}
    return status
