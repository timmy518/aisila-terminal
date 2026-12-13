"""토스 체결 시장별 전달."""
import sys

from broker.hours import hours_of
from broker.kr_trade import accumulate
from broker.us_state import US

def emit_trade(kind, sym, price, ms, vol):
    if kind == "kr":
        return accumulate(sym, price, ms, vol)
    yr, hours = sys.modules.get("yahoo_relay"), hours_of(ms / 1000)
    if yr is None or hours is None or not US["src"]: return False  # 아는 장 구분 밖의 체결은 버린다
    yr.inject([(sym, price, hours, ms)], US["src"])
    return True
