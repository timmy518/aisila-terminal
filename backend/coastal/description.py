"""조위 관측 상태 설명."""

STATE_KO = {"normal": "평소", "high": "평소보다 큼", "over": "기준 넘음 — 쓰나미 의심 후보 (근거 있음)", "anom": "조위 이상 — 쓰나미 근거 없음 (풍랑·부진동 가능, 알림 안 냄)", "show": "표시만 (자료 튐이 커서 세지 않음)", "nobase": "기준 재는 중", "nodata": "자료 없음"}


def how(r, labels=None):
    """상태 글 — 근거(쓰나미 근거 지진·공식 정보)·특보·오류를 붙인다. ioc_tide 도 쓴다"""
    s = (labels or STATE_KO).get(r["state"], r["state"])
    if r.get("basis"): s += " · 근거: " + r["basis"]
    if r.get("wx"): s += " · 특보: " + r["wx"]
    if r.get("error"): s += " · " + r["error"]
    return s
