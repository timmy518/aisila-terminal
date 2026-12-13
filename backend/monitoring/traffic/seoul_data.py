"""서울 교통 자료 해석."""
import json
from xml.etree import ElementTree as ET

from monitoring.traffic.seoul_http import seoul_raw

def seoul(key, service, start=1, end=1000, fmt="json"):
    """서울 열린데이터광장 공개 API를 {list_total_count, RESULT, row: [...]} 꼴로. JSON이 아니면 XML로 읽는다 (돌발 정보 AccInfo는 XML로만 준다). 열쇠·신청이 잘못되면 RESULT만 온다"""
    text = seoul_raw(key, service, start, end, fmt)
    s = text.strip()
    body = None
    if s[:1] == "{":
        try: body = json.loads(s)
        except ValueError: body = None
    if body is None and s[:1] == "<":
        try:
            root = ET.fromstring(s.encode("utf-8"))
            node = root if root.tag == service else root.find(service)
            if node is None and root.find("RESULT") is not None: node = root
            if node is not None:
                res = node.find("RESULT")
                body = {service: {"list_total_count": node.findtext("list_total_count"), "RESULT": {"CODE": res.findtext("CODE") if res is not None else "", "MESSAGE": res.findtext("MESSAGE") if res is not None else ""},
                                  "row": [{c.tag: (c.text or "").strip() for c in r} for r in node.iter("row")]}}
                if root.tag != service and root.find(service) is None: body = {"RESULT": body[service]["RESULT"]}
        except ET.ParseError: body = None
    if body is None: raise RuntimeError("서울 열린데이터 응답을 읽지 못함: " + " ".join(s.split())[:140])
    if not isinstance(body, dict) or service not in body:
        r = (body.get("RESULT") if isinstance(body, dict) else None) or {}
        raise RuntimeError(f"서울 열린데이터 {r.get('CODE', '')} {str(r.get('MESSAGE', ''))[:70]}".strip() or "서울 열린데이터 응답에 자료가 없음")
    return body[service]
