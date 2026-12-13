"""국내 종목 식별·거래소 확인."""
import re

from fastapi import HTTPException

from markets.http import SESSION
from markets.instruments import RE_KR_TICKER
from research.cache import stock_cached
from research.symbols import clean_symbol

def load_kr_basic(code):
    res = SESSION.get(f"https://m.stock.naver.com/api/stock/{code}/basic", timeout=6)
    res.raise_for_status()
    data = res.json()
    board = (data.get("stockExchangeType") or {}).get("code")
    if data.get("itemCode") != code or board not in ("KS", "KQ"):
        raise ValueError("코스피·코스닥 종목을 찾지 못했습니다")
    return data


def research_symbol(sym):
    sym = sym.strip().upper()
    if re.fullmatch(r"[0-9]{6}", sym) or RE_KR_TICKER.fullmatch(sym):
        code = sym[:6]
        data = stock_cached("국내 시세", code, load_kr_basic, 30)
        listed = code + "." + data["stockExchangeType"]["code"]
        if sym != code and sym != listed:
            raise HTTPException(status_code=404, detail="해당 거래소에서 종목을 찾지 못했습니다")
        return listed
    return clean_symbol(sym)
