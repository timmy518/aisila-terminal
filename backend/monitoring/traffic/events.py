"""도로 돌발 응답 해석."""
from xml.etree import ElementTree as ET

from monitoring.cache import cached
from monitoring.traffic.national import its

def its_events(key):
    """한국 도로의 돌발 상황 전부 (국가교통정보센터 '돌발상황정보', 전국을 한 번에, 1분 붙잡음). 한 건의 칸: type(고속도로·국도…), eventType(교통사고·공사·작업·기상·재난·기타돌발),
    eventDetailType, startDate·endDate(YYYYMMDDHHMMSS, 한국 시각), coordX·coordY, roadName, roadNo, roadDrcType(방향), lanesBlockType, lanesBlocked, message"""
    def make():
        res = its("eventInfo", key, type="all", eventType="all", minX=124, maxX=132, minY=33, maxY=39)
        try:
            body = res.json()
            box = body.get("body") or (body.get("response") or {}).get("body") or body.get("response") or {}
            items = box.get("items") or box.get("data") or []
            if isinstance(items, dict): items = items.get("item") or []
            return items if isinstance(items, list) else [items]
        except ValueError:  # JSON이 아니라 XML로 올 때
            return [{c.tag: (c.text or "") for c in item} for item in ET.fromstring(res.content).iter("item")]
    return cached("its_events", 60, make)
