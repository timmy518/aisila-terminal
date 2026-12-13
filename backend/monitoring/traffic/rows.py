"""도로 돌발 목록과 시각 필터."""
import re
import time
from datetime import datetime, timedelta, timezone

from monitoring.traffic.messages import event_text

INCIDENT_COLS = ["lon", "lat", "name", "kind", "road", "dir", "lanes", "detail", "ts", "until"]
RE_ACCIDENT_WORD = re.compile(r"사고|추돌|충돌|전복|전도|화재|고장|낙하물|견인")
RE_ROAD_REQUEST = re.compile(r"국민참여단|포트홀|보도블록|맨홀|보수|요청|바랍니다|해\s*주세요|제보|민원")  # 도로를 고쳐 달라는 시민 신고
# 도로공사가 '기타'로 올리는 안내를 가른다: 차단(임시폐쇄·장기차단·통행 제한), 공사(작업), 휴게소 안내(화장실·주유소 이용불가)
RE_ETC_CLOSED = re.compile(r"폐쇄|차단|통제|통행\s*제한|진입\s*금지|우회")
RE_ETC_WORK = re.compile(r"공사|작업|보수|정비")
RE_ETC_SERVICE = re.compile(r"화장실|주유소|충전소|휴게소|영업|이용\s*불가|점검")


def incident_rows(items, accidents, now=None):
    """돌발 상황을 지도에 올릴 줄로. accidents: 참이면 교통사고만, 거짓이면 그 밖(공사·작업·기상·재난 등). 끝난 것과 묵은 것은 뺀다 (사고는 이틀, 그 밖은 끝나는 때가 지났으면).
    사고로 분류돼 오지만 실은 도로를 고쳐 달라는 시민 신고(포트홀 등)는 어느 쪽에도 넣지 않고, 정체 알림(소통 정보)도 넣지 않는다"""
    now, rows = now or time.time(), []
    def stamp(text):
        try: return datetime.strptime(str(text)[:14], "%Y%m%d%H%M%S").replace(tzinfo=timezone(timedelta(hours=9))).timestamp()
        except ValueError: return 0
    for e in items:
        try: lon, lat = float(e.get("coordX")), float(e.get("coordY"))
        except (TypeError, ValueError): continue
        kind = str(e.get("eventType") or "").strip() or "기타"
        if (kind == "교통사고") != accidents or not (124 <= lon <= 132 and 33 <= lat <= 39): continue
        start, end = stamp(e.get("startDate")), stamp(e.get("endDate"))
        if accidents and (not start or now - start > 2 * 86400 or (end and end < now)): continue
        if not accidents and ((end and end < now) or (not end and now - start > 365 * 86400)): continue  # 끝났거나, 끝나는 때 없이 1년 넘게 남아 있는 것
        road = " ".join(str(e.get("roadName") or "").split()) or (f"국도{e.get('roadNo')}호선" if str(e.get("type")) == "국도" and e.get("roadNo") else str(e.get("type") or ""))
        detail = str(e.get("eventDetailType") or "").strip()
        tag, named, said, text = event_text(" ".join(str(e.get("message") or "").split()), road)
        if accidents and not detail and (RE_ROAD_REQUEST.search(text) or (tag and not RE_ACCIDENT_WORD.search(text))): continue  # 사고가 아니라 도로 보수 신고
        if not accidents and detail == "차량증가/정체": continue  # 소통 정보는 다루지 않는다
        if named and road in ("", "기타"): road = named
        if tag and kind == "기타": kind = tag  # 지자체의 '행사'·'통제'
        if kind == "기타": kind = "차단" if RE_ETC_CLOSED.search(text) else "공사" if RE_ETC_WORK.search(text) else "휴게소 안내" if RE_ETC_SERVICE.search(text) else "기타"
        lanes = said or " ".join(x for x in (str(e.get("lanesBlockType") or "").strip(), str(e.get("lanesBlocked") or "").strip()) if x)
        direction = str(e.get("roadDrcType") or "").strip()
        if direction in ("기점", "종점", "시점"): direction += " 방향"
        rows.append([round(lon, 5), round(lat, 5), " · ".join(x for x in (road, direction, text) if x)[:140], kind, road, direction, lanes, detail, int(start), int(end)])
    rows.sort(key=lambda r: -r[8])
    return rows
