"""선물·옵션 지표 조립."""
from regional.crypto.futures import funding, interest, ratio
import time

from regional.formats import sign
from regional.http import get
from regional.memo import memo

def crypto_deriv(ctx):
    """선물·옵션 시장: 펀딩비, 미결제약정, 롱·숏 비율(바이낸스), 내재변동성(데리비트)"""
    rows = []
    def add(fn):
        try: rows.extend(x for x in fn() if x)
        except Exception as e: print(f"[regions] 크립토 파생 실패: {type(e).__name__}: {str(e)[:80]}")
    for sym, name in (("BTCUSDT", "비트코인"), ("ETHUSDT", "이더리움")):
        add(lambda: funding(sym, name))
        add(lambda: interest(sym, name))
        add(lambda: ratio(sym, name))
    now = int(time.time() * 1000)
    for cur, name in (("BTC", "비트코인"), ("ETH", "이더리움")):
        def dvol(cur=cur, name=name):
            d = memo("dvol_" + cur, 600, lambda: get(f"https://www.deribit.com/api/v2/public/get_volatility_index_data?currency={cur}&start_timestamp={now - 120 * 86400000}&end_timestamp={now}&resolution=1D").json()["result"]["data"])
            v = [x[4] for x in d]
            return [{"name": f"{name} 내재변동성 (DVOL)", "value": f"{v[-1]:.1f}", "chg": sign(v[-1] - v[-2], 1), "cls": "flat", "note": "옵션 가격에 담긴 앞으로 30일의 예상 변동성, 연율 % (데리비트). 주식의 VIX에 해당", "spark": [round(x, 2) for x in v]}]
        add(dvol)
    if not rows: raise RuntimeError("파생 자료를 받지 못함")
    return {"kind": "rows", "sub": "바이낸스 선물 · 데리비트", "rows": rows}
