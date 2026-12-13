"""국내외 공시·내부자 API."""
import re

from fastapi import APIRouter, HTTPException

from markets.instruments import RE_KR_TICKER
from research.cache import stock_cached
from research.dart_filings import load_dart_filings
from research.filings import load_stock_filings
from research.insiders import load_stock_insider
from research.korean import research_symbol
from research.ownership import dart_ownership_changes

router = APIRouter()

@router.get("/stock/{sym}/insider")
def get_stock_insider(sym: str, page: int = 1, receipt: str = ""):
    sym = research_symbol(sym)
    if RE_KR_TICKER.fullmatch(sym):
        if not 1 <= page <= 10000: raise HTTPException(status_code=400, detail="잘못된 공시 페이지입니다")
        if receipt:
            if not re.fullmatch(r"[0-9]{14}", receipt): raise HTTPException(status_code=400, detail="잘못된 접수번호입니다")
            data = stock_cached("DART 세부변동", receipt, dart_ownership_changes, 900)
            if data.get("stock", sym[:6]) != sym[:6]: raise HTTPException(status_code=404, detail="다른 종목의 보고서입니다")
            return data
        return stock_cached(f"DART 소유보고 {page}", sym, lambda ticker: load_dart_filings(ticker, page, ownership=True), 900)
    return stock_cached("내부자", sym, load_stock_insider, 3600)


@router.get("/stock/{sym}/filings")
def get_stock_filings(sym: str, page: int = 1):
    sym = research_symbol(sym)
    if page < 1 or page > 10000: raise HTTPException(status_code=400, detail="잘못된 공시 페이지입니다")
    if RE_KR_TICKER.fullmatch(sym):
        return stock_cached(f"DART 공시 {page}", sym, lambda ticker: load_dart_filings(ticker, page), 900)
    return stock_cached("공시", sym, load_stock_filings, 900)
