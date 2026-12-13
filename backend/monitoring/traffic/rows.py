"""도로 돌발 목록과 시각 필터."""
from monitoring.traffic.incident_detail import describe_incident
from monitoring.traffic.incident_lifetime import active_incident
from monitoring.traffic.incident_time import incident_stamp
import time


INCIDENT_COLS = ["lon", "lat", "name", "kind", "road", "dir", "lanes", "detail", "ts", "until"]
def incident_rows(items, accidents, now=None):
    """돌발 상황을 지도에 올릴 줄로. accidents: 참이면 교통사고만, 거짓이면 그 밖(공사·작업·기상·재난 등). 끝난 것과 묵은 것은 뺀다 (사고는 이틀, 그 밖은 끝나는 때가 지났으면).
    사고로 분류돼 오지만 실은 도로를 고쳐 달라는 시민 신고(포트홀 등)는 어느 쪽에도 넣지 않고, 정체 알림(소통 정보)도 넣지 않는다"""
    now, rows = now or time.time(), []
    for e in items:
        try: lon, lat = float(e.get("coordX")), float(e.get("coordY"))
        except (TypeError, ValueError): continue
        kind = str(e.get("eventType") or "").strip() or "기타"
        if (kind == "교통사고") != accidents or not (124 <= lon <= 132 and 33 <= lat <= 39): continue
        start, end = incident_stamp(e.get("startDate")), incident_stamp(e.get("endDate"))
        if not active_incident(accidents, start, end, now): continue
        details = describe_incident(e, accidents, kind)
        if not details: continue
        road, text, kind, direction, lanes, detail = details
        rows.append([round(lon, 5), round(lat, 5), " · ".join(x for x in (road, direction, text) if x)[:140], kind, road, direction, lanes, detail, int(start), int(end)])
    rows.sort(key=lambda r: -r[8])
    return rows
