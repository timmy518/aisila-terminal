"""실시간 체결 공유 목록."""
import threading
import time

from markets.tape_symbols import TAPE_STOCKS, TAPE_STOCKS_KR
from markets.universe import ALL_SYMBOLS

# 실시간 시세 합류. 여러 무료 출처가 주는 새 값을 한 줄로 모아 화면에 넘긴다 (화면은 /trades를 끊임없이 이어 받는다).
#  - Finnhub 웹소켓(f): 미국주식 건별 체결. 열쇠(finnhub_key)를 브라우저에 내보내지 않으려고 서버가 받는다. 무료 등급은 연결 하나에 50종목
#  - 구글 파이낸스 일괄 조회(g): 미국주식·ETF·지수의 마지막 값을 정규장에는 2초마다, 장외 시간에는 10초마다 (재 보니 장외 시간의 구글 값은 Yahoo보다 1분쯤 늦어 자주 물어도 얻는 것이 없다).
#    비공식 경로 (간격: data/settings.json의 google_poll_sec, 0이면 끈다)
#  - 네이버 국내 현재가(n): 국내 종목과 코스피·코스닥을 2초마다 (간격: naver_poll_sec, 0이면 끈다)
# 화면은 여기에 브라우저가 직접 받는 Yahoo 스트림을 더해, 종목마다 시각이 가장 새로운 값만 쓴다.
# 조회는 그 시장이 열려 있고 보는 화면이 있을 때만 돈다 (마지막 요청 뒤 1분이면 멈춘다. Finnhub 연결은 5분 뒤)
FH = {"thread": None, "seen": 0.0, "state": "열쇠 없음", "seq": 0, "trades": [], "want": {}, "count": 0, "bad": "", "waiting": 0, "key": ("", 0.0)}
FH_COND = threading.Condition()


def _emit(rows):
    """새 값들을 줄에 넣고 기다리는 화면들을 깨운다. rows: (종목, 가격, 시각 ms, 수량, 출처)"""
    if not rows: return
    with FH_COND:
        for row in rows:
            FH["seq"] += 1
            FH["trades"].append((FH["seq"],) + tuple(row))
        if len(FH["trades"]) > 8000: del FH["trades"][:3000]
        FH_COND.notify_all()


def _watched():  # 화면이 보는 종목: 체결 테이프, 주요 시장 목록, 떠 있는 차트
    now = time.time()
    with FH_COND:
        wanted = FH["want"].copy()
        kr = list(TAPE_STOCKS_KR) if now - FH.get("kr_tape", 0.0) < 60 else []  # 국내 테이프는 화면이 볼 때만 (10-28 — 토스 국내 웹소켓 구독·네이버 조회가 그때만 는다)
    return list(dict.fromkeys(list(TAPE_STOCKS) + ALL_SYMBOLS + kr + [sym for sym, at in wanted.items() if now - at < 300]))
