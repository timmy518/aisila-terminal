"""선물·옵션 지표 조립."""
from regional.crypto.dvol import dvol
from regional.crypto.futures import funding, interest, ratio
import time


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
        add(lambda: dvol(cur, name, now))
    if not rows: raise RuntimeError("파생 자료를 받지 못함")
    return {"kind": "rows", "sub": "바이낸스 선물 · 데리비트", "rows": rows}
