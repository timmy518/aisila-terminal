"""국내 지도 화면 등록."""
import time

from kmap.state import LIVE, LIVE_LOCK
from kmap.workers import _rest_thread_locked, _start_rest

def _note_view(idx, stocks, tail):
    """화면이 이 지도를 보고 있다 — 종목 목록(시가총액 순)을 기억하고, 장중이면 현재가 조회를 띄운다 (이미 돌고 있으면 그대로)"""
    with LIVE_LOCK:
        LIVE["views"][idx] = time.time()
        LIVE["syms"][idx] = [(s["cap"], s["sym"] + tail) for s in stocks]
        th = _rest_thread_locked()
    _start_rest(th)
