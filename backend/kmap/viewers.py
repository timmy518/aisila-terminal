"""국내 지도 활성 화면과 구독 순서."""
import time

from kmap.clock import _kr_open
from kmap.state import LIVE, VIEW_TTL

def _viewing():
    """지금 화면이 보고 있는 지도들 (VIEW_TTL 초 안에 /kmap 이나 /kmap/ticks 를 부른 것)"""
    now = time.time()
    return tuple(sorted(idx for idx, at in list(LIVE["views"].items()) if now - at < VIEW_TTL))


def _receiving():
    """지도 전용 실시간 줄(/kmap/ticks)을 이어 받는 화면이 있나 (VIEW_TTL 초 안) — 없으면 토스 실시간 연결·현재가 조회를 쓰지 않는다
    (재시작 뒤 새로 고치지 않은 옛 화면은 /kmap 만 부르고 줄은 안 받는다 — 검토 지적)"""
    return time.time() - LIVE["tick_seen"] < VIEW_TTL


def live_syms():
    """토스 국내 실시간 연결에 더할 지도 종목 — Yahoo 꼴(005930.KS), 시가총액 큰 순. 보는 지도·받는 화면이 없거나 장 밖이면 빈 목록.
    toss.kr_wanted 가 1초에 한 번 부르고, 같은 1초 안에는 기억한 것을 준다"""
    if not (_kr_open() and _receiving()): return []
    views = _viewing()
    key, at, out = LIVE["merged"]
    if key == views and time.time() - at < 1.0: return out
    pairs = [p for idx in views for p in LIVE["syms"].get(idx) or []]
    out = [sym for _, sym in sorted(pairs, key=lambda p: -p[0])]
    LIVE["merged"] = (views, time.time(), out)
    return out
