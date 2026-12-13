"""실시간·전일 옵션 조회 시점."""
import time

from options.ny_time import _ny_now, _ny_ts
from options.trading_days import _us_open, _us_step

NY_OPEN, NY_CLOSE = 9 * 3600 + 30 * 60, 16 * 3600  # 뉴욕 정규장 (그날 0시부터 초)


def _md_session(ts=None):
    """MarketData.app 무료가 지금 줄 수 있는 가장 새 거래일과, 그다음 자료가 열리는 때(유닉스 초).
    무료는 '다 닫힌 장'만 준다 — 그날 자료는 다음 거래일 9:30:01 ET 에 열린다(12-08 07:50 ET 에 12-07 을 물으니 402 'the latest available is 2026-12-04').
    그래서 9:30:01 이 지난 가장 최근 거래일(last)의 앞 거래일이 가장 새 것이고, last 다음 거래일 9:30:01 에 last 의 자료가 열린다"""
    now = _ny_now(ts)
    day, sec = now.date(), now.hour * 3600 + now.minute * 60 + now.second
    last = day if _us_open(day) and sec > NY_OPEN else _us_step(day, -1)
    return _us_step(last, -1), _ny_ts(_us_step(last, 1), NY_OPEN + 1)


def _live_session(ts=None):
    """장중에 바뀌는 출처(Alpaca)의 거래일 · 장이 열려 있는가 · 다음에 다시 받을 때.
    오늘 9:30 이 지났으면 오늘(장중엔 15분마다, 마감 뒤엔 다음 거래일 개장까지), 아니면 앞 거래일(오늘·다음 거래일 개장까지)"""
    now = _ny_now(ts)
    day, sec = now.date(), now.hour * 3600 + now.minute * 60 + now.second
    if _us_open(day) and sec >= NY_OPEN:
        live = sec < NY_CLOSE
        return day, live, ((time.time() if ts is None else ts) + 900) if live else _ny_ts(_us_step(day, 1), NY_OPEN + 1)
    return _us_step(day, -1), False, _ny_ts(day if _us_open(day) else _us_step(day, 1), NY_OPEN + 1)
