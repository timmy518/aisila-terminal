"""도로 돌발 문구의 표시 항목 선정."""
from monitoring.traffic.incident_words import (
    RE_ACCIDENT_WORD,
    RE_ETC_CLOSED,
    RE_ETC_SERVICE,
    RE_ETC_WORK,
    RE_ROAD_REQUEST,
)
from monitoring.traffic.messages import event_text


def describe_incident(e, accidents, kind):
    road = " ".join(str(e.get("roadName") or "").split()) or (f"국도{e.get('roadNo')}호선" if str(e.get("type")) == "국도" and e.get("roadNo") else str(e.get("type") or ""))
    detail = str(e.get("eventDetailType") or "").strip()
    tag, named, said, text = event_text(" ".join(str(e.get("message") or "").split()), road)
    if accidents and not detail and (RE_ROAD_REQUEST.search(text) or (tag and not RE_ACCIDENT_WORD.search(text))): return None  # 사고가 아니라 도로 보수 신고
    if not accidents and detail == "차량증가/정체": return None  # 소통 정보는 다루지 않는다
    if named and road in ("", "기타"): road = named
    if tag and kind == "기타": kind = tag  # 지자체의 '행사'·'통제'
    if kind == "기타": kind = "차단" if RE_ETC_CLOSED.search(text) else "공사" if RE_ETC_WORK.search(text) else "휴게소 안내" if RE_ETC_SERVICE.search(text) else "기타"
    lanes = said or " ".join(x for x in (str(e.get("lanesBlockType") or "").strip(), str(e.get("lanesBlocked") or "").strip()) if x)
    direction = str(e.get("roadDrcType") or "").strip()
    if direction in ("기점", "종점", "시점"): direction += " 방향"
    return road, text, kind, direction, lanes, detail
