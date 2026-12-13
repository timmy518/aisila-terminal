"""지진 알림 통합 API."""
import time

from fastapi import APIRouter

from seismic.alerts.ioc_tide import ioc_items
from seismic.alerts.japan import jp_items
from seismic.alerts.korean_quakes import kr_items
from seismic.alerts.korean_tide import tide_items
from seismic.alerts.korean_tsunami import kr_tsunami_items
from seismic.alerts.rules import RULES

router = APIRouter()

@router.get("/alerts")
def alerts():
    now = time.time()
    items = []
    for part in (kr_tsunami_items, kr_items, jp_items, tide_items, ioc_items):
        try: items += part(now)
        except Exception: pass
    items.sort(key=lambda x: -x["ts"])
    return {"rules": RULES, "items": items, "now": int(now)}
