"""Finnhub 구독 종목 선택."""
import time

from markets.instruments import RE_US_TICKER
from markets.tape_symbols import TAPE_STOCKS
from streaming.trades import FH, FH_COND

def _fh_wanted():
    now = time.time()
    with FH_COND:
        wanted = FH["want"].copy()
    extra = sorted((sym for sym, at in wanted.items() if now - at < 300 and sym not in TAPE_STOCKS and RE_US_TICKER.match(sym)), key=lambda sym: -wanted[sym])
    return set(list(TAPE_STOCKS) + extra[:50 - len(TAPE_STOCKS)])
