"""달력 데이터 조립."""
import threading
import time

from events.massive import CAL_EXTRA
from events.merge import _with_extra
from events.refresh import CAL, _refresh_calendar
from markets.names import with_korean

def calendar_data():
    if time.time() - CAL["ts"] > 6 * 3600 and not CAL["busy"]:
        CAL["busy"] = True
        threading.Thread(target=_refresh_calendar, daemon=True).start()
    flat = lambda kind: [e for day in sorted(CAL[kind]) for e in CAL[kind][day]]
    return {"events": flat("econ"), "earnings": with_korean(flat("earn")), "dividends": with_korean(_with_extra(flat("div"), CAL_EXTRA["div"])),
            "splits": with_korean(_with_extra(CAL["splits"], CAL_EXTRA["splits"])), "loading": CAL["busy"]}
