"""도로 통제 문구 해석."""
import re

RE_EVENT_TAG = re.compile(r"^<([^<>]{1,10})>::")  # 지자체가 올리는 글은 '<공사>::도로::어디부터::어디까지::차로::내용' 꼴이다

RE_LANES_HEAD = re.compile(r"^\(([^()]*(?:차로|갓길)[^()]*)\)")  # 도로공사의 글은 '(2,3차로) 승용차 관련 사고 처리중'처럼 차로로 시작한다


def event_text(text, road):
    """돌발 글을 읽기 좋게: (꼬리표, 글에 적힌 도로, 차로, 글). 지자체 꼴('<공사>::도로::어디부터::어디까지::차로::내용')이 아니면 꼬리표와 도로는 빈 글"""
    m = RE_EVENT_TAG.match(text)
    if not m:
        head = RE_LANES_HEAD.match(text)
        return "", "", head.group(1).strip() if head else "", text
    parts = [p.strip() for p in text[m.end():].split("::")]
    if len(parts) < 4: return m.group(1), "", "", " ".join(p for p in parts if p)
    name, start, end, lanes, notes = parts[0], parts[1], parts[2], parts[3], [p for p in parts[4:] if p]
    span = start if start == end or not end else f"{start} → {end}" if start else end
    if span == name: span = ""
    if name and span and name != road and road not in ("", "기타"): span = f"{name} {span}"  # 글에 적힌 도로가 다르면 그것도 보여 준다
    return m.group(1), name, lanes, " · ".join(x for x in (span, *notes) if x)
