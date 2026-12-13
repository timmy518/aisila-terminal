"""주간 경제 일정."""
from datetime import datetime

import requests

from events.titles import _cal_title
from markets.cache import Cache
from markets.http import HEADERS

def load_calendar():
    res = requests.get("https://nfs.faireconomy.media/ff_calendar_thisweek.json", headers=HEADERS, timeout=8)
    res.raise_for_status()
    events = []
    for e in res.json():
        if e.get("country") != "USD" or e.get("impact") not in ("High", "Medium", "Holiday"): continue
        events.append({"ts": int(datetime.fromisoformat(e["date"]).timestamp()), "title": _cal_title(e["title"]),
                       "impact": e["impact"], "forecast": e.get("forecast", ""), "previous": e.get("previous", "")})
    return sorted(events, key=lambda e: e["ts"])


CALENDAR = Cache("경제일정", load_calendar, 3600)
