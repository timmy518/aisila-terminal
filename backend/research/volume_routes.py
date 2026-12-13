"""공매도·장중 거래량 API."""
import re

from fastapi import APIRouter, HTTPException

from markets.hours import _kr_hours
from markets.instruments import RE_KR_TICKER
from research.cache import STOCK_CACHE, stock_cached
from research.intraday import live_ttl, load_stock_intraday
from research.korean import research_symbol
from research.kr_short import _kr_short_ttl, load_kr_short
from research.short_interest import load_stock_short
from research.symbols import clean_symbol

router = APIRouter()

@router.get("/stock/{sym}/short")
def get_stock_short(sym: str):
    s = (sym or "").strip().upper()
    if re.fullmatch(r"[0-9]{6}", s) or RE_KR_TICKER.fullmatch(s):  # 국내 종목: 토스 공매도 동향·대차거래 (12-08, load_kr_short)
        s = research_symbol(s)
        try: return stock_cached("국내 공매도", s, load_kr_short, _kr_short_ttl)
        except HTTPException as e:  # 받지 못한 까닭(토스 오류 글 — 열쇠·IP 값은 들어 있지 않다)을 화면에 붙여 준다
            c = STOCK_CACHE.get(("국내 공매도", s))
            why = (c.stale() or {}).get("error", "") if c else ""
            raise HTTPException(status_code=e.status_code, detail=(f"{e.detail} — {why}" if why else e.detail)[:300]) from None
    return stock_cached("공매도", clean_symbol(sym), load_stock_short, 6 * 3600)


@router.get("/stock/{sym}/intraday")
def get_stock_intraday(sym: str):
    sym = research_symbol(sym)
    ttl = (lambda: 60 if _kr_hours() else 900) if RE_KR_TICKER.fullmatch(sym) else live_ttl
    return stock_cached("장중거래량", sym, load_stock_intraday, ttl)
