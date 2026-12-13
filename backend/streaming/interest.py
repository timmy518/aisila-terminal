"""화면별 실시간 종목 등록."""
from markets.instruments import RE_KR_TICKER, RE_US_TICKER
from streaming.google import G_IDS
from streaming.naver import N_INDEX
from streaming.trades import FH, FH_COND


def watch_symbols(syms, tape, now):
    with FH_COND:
        if tape == "kr": FH["kr_tape"] = now  # 시장 탭이 국내 체결 테이프를 보는 중 (10-28) — _watched 가 국내 40종목을 넣는다
        for sym in syms.upper().split(",")[:30]:
            sym = sym.strip()
            if RE_US_TICKER.match(sym) or RE_KR_TICKER.match(sym) or sym in G_IDS or sym in N_INDEX: FH["want"][sym] = now
