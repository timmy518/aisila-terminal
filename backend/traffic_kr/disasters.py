"""교통 재난 목록."""
import time

from traffic_kr.coordinates import where
from traffic_kr.incident_codes import DIS_DETAIL, DIS_DONE, DIS_KIND, DIS_STATE, LANES_KO, RE_TEST
from traffic_kr.read import get
from traffic_kr.timestamps import stamp

def disaster_rows(now=None):
    """지금 이어지는 재난 (최근 7일 치를 물어 끝난 것·시험 글을 뺀다, 5분 붙잡음)"""
    now = now or time.time()
    day = lambda t: time.strftime("%Y%m%d", time.gmtime(t + 9 * 3600))
    items = get("disasterInfo", "map", {"category": "D", "eventType": "all", "startDate": day(now - 7 * 86400), "endDate": day(now), "minX": 124, "maxX": 132, "minY": 33, "maxY": 39}, 300)
    rows = []
    for e in items:
        code = str(e.get("eventType") or "")
        at = where(e.get("locationInfo") or e.get("LocationInfo") or e.get("locationGeometry"))
        if not at: continue
        text = " ".join(str(e.get("message") or "").split()); soc = " ".join(str(e.get("socName") or "").split())
        if RE_TEST.search(text) or RE_TEST.search(soc): continue
        status = str(e.get("status") or "").strip()
        state = DIS_STATE.get(code, {}).get(status, status)
        if state in DIS_DONE: continue
        start, end = stamp(e.get("startDate")), stamp(e.get("endDate"))
        if end and end < now: continue
        kind = DIS_KIND.get(code, code or "재난")
        road = " ".join(str(e.get("roadName") or "").split())
        detail = DIS_DETAIL.get(code, {}).get(str(e.get("eventDetailType") or ""), "") or (f"세부 {e.get('eventDetailType')}" if e.get("eventDetailType") else "")
        block = LANES_KO.get(str(e.get("lanesBlockType") or ""), "")
        lanes = " ".join(x for x in (block, str(e.get("lanesBlocked") or "").strip()) if x and x != "None")
        name = " · ".join(x for x in (kind, soc, text) if x)[:140]
        rows.append([at[0], at[1], name, kind, road if road != "null" else "", state, lanes, detail, int(start), int(end)])
    rows.sort(key=lambda r: -r[8])
    return rows
