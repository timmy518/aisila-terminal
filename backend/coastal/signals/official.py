"""공식 지진해일 발표 조회."""

def _official(errs):
    """공식 쓰나미 정보 이름 또는 '' — 한국 기상청 지진해일 경보·주의보·정보(kma.tsunami_state, 60초 보관)가 먼저, 없으면 일본 기상청 예보 이상. 오류는 errs 에 덧붙인다"""
    try:
        import kma
        k = kma.tsunami_state()
        if k.get("error"): errs.append("기상청 지진해일 정보: " + k["error"])
        if k.get("official"): return "공식 쓰나미 정보(" + k["official"] + ")"
    except Exception as e: errs.append("기상청 지진해일 정보: " + type(e).__name__)
    try:
        import jp_tsunami
        if (jp_tsunami.tsunami_state().get("level") or 0) >= 1: return "공식 쓰나미 정보(일본 기상청)"
    except Exception as e: errs.append("일본 기상청 쓰나미 정보: " + type(e).__name__)
    return ""


def official():
    """지금 공식 쓰나미 정보가 있으면 그 이름(한국 기상청이 먼저, 없으면 일본 기상청), 없으면 '' — 조위 알림(quake_alerts)이 '1곳만 넘어도'를 정할 때 쓴다.
    basis() 와 같은 판단(_official)이지만 지진 목록·기상특보는 다시 모으지 않는다: 지진 알림 요청(/quake/alerts) 안에서 불리므로 USGS·기상특보를 받느라 알림이 늦어지지 않게"""
    return _official([])
