"""토스 구독 유효 시간."""
import time

from broker.channels import DECL, KR_LIVE_QUIET, STREAMS, SUBS, US_WANT

def kr_live_codes():
    """국내 실시간 연결로 지금 받는 종목 코드(6자리) = 서버가 확정한 구독 ∩ 마지막으로 보낸 선언 — 연결이 받는 중이고 KR_LIVE_QUIET 초 안에 체결이 왔을 때만.
    아니면 빈 집합 → 한국 지도는 그 종목도 토스 현재가로 조회한다 (11-06)"""
    S = STREAMS["kr"]
    if S["state"] != "받는 중" or time.time() - S["last_trade"] > KR_LIVE_QUIET: return set()
    return SUBS["kr"] & DECL["kr"]


def us_wanted():
    """미국 웹소켓에 붙일 종목 — us_loop 이 10초 안에 골라 둔 것만 (us_loop 이 쉬면 비고, 1분 뒤 연결이 닫힌다)"""
    if time.time() - US_WANT["at"] > 10: return {}
    return {c: s for c, s in US_WANT["codes"].items() if c not in STREAMS["us"]["rejected"]}
