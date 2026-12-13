"""토스 국내 실시간 시세 우선순위."""
import sys
import time

from broker.channels import KR_ROUTE, RE_KR, STREAM, WS_MAX

def kr_wanted():
    """지금 붙어 받을 국내 종목 {코드 6자리: 화면의 종목 이름} — 국내 장 시간일 때만.
    ① 화면이 보는 국내 종목(streaming.trades._watched — 테이프·차트): /trades 를 1분 안에 부른 화면이 있을 때 (예전 그대로)
    ② 한국 지도를 보는 동안(kr_map.live_syms — 지도 전용 줄 /kmap/ticks 를 30초 안에 부름) 지도 종목을 시가총액 큰 순으로 남는 자리에 (11-06).
    어느 쪽 때문에 받는지를 KR_ROUTE 에 적어 둔다 — 체결을 넘길 곳(①은 streaming.trades._emit, ②는 kr_map.push)을 _send_kr 가 가른다"""
    from streaming.trades import FH, _watched
    from markets.hours import _kr_hours
    try:
        if not _kr_hours(): return {}
        syms = [s for s in _watched() if RE_KR.match(s)] if time.time() - FH["seen"] <= 60 else []
    except Exception: return {}
    out = {}
    for s in syms:
        if s[:6] not in STREAM["rejected"] and len(out) < WS_MAX: out[s[:6]] = s
    watch, mapc = set(out), set()
    # Only a mounted map can request additional subscriptions.
    if "kr_map" in sys.modules:
        try:
            from kmap.viewers import live_syms
            extra = live_syms()
        except Exception:
            extra = []
        for s in extra:
            code = s[:6]
            if not RE_KR.match(s) or code in STREAM["rejected"]: continue
            if code in out: mapc.add(code)
            elif len(out) < WS_MAX: out[code] = s; mapc.add(code)
    KR_ROUTE["watch"], KR_ROUTE["map"] = watch, mapc
    return out
