"""종목·지수 검색 API."""
import re
import time

from fastapi import APIRouter

from markets.http import SESSION
from markets.instruments import RE_KR_TICKER
from markets.names import NAMES
from markets.tickers import ticker_key
from news.scripts import RE_HANGUL
from research.symbols import RE_SYMBOL

router = APIRouter()

US_EXCHANGES = {"NMS", "NYQ", "NGM", "NCM", "ASE", "PCX", "BTS", "NAS", "NYS"}
SEARCH_CACHE = {}
RE_ANY_SYMBOL = re.compile(r"^[A-Z0-9^=.\-]{1,24}$")
SEARCH_TYPES = ("EQUITY", "ETF", "INDEX", "FUTURE", "CURRENCY", "CRYPTOCURRENCY", "MUTUALFUND")


@router.get("/search")
def search_symbols(q: str = "", scope: str = ""):
    """티커나 이름(영어·한국어)으로 종목을 찾는다. 기본은 미국 상장 종목, research는 국내 상장 종목도 포함한다.
    scope=all이면 차트용: 전 세계 주식·펀드·지수·선물·환율·크립토까지, 한글이면 국내 종목(네이버의 종목 이름 찾기)도 찾는다."""
    q, wide, research = q.strip()[:40], scope == "all", scope == "research"
    if not q: return {"rows": []}
    key = ("all:" if wide else "research:" if research else "") + q.lower()
    hit = SEARCH_CACHE.get(key)
    if hit and time.time() - hit[0] < 3600: return {"rows": hit[1]}
    rows, seen = [], set()
    numeric = bool(re.fullmatch(r"[0-9]{6}", q))
    names = {} if numeric else NAMES.get() or {}
    if RE_HANGUL.search(q) or (numeric and research):
        if wide or research:
            try:
                res = SESSION.get("https://ac.stock.naver.com/ac", params={"q": q, "target": "stock,index"}, headers={"Referer": "https://m.stock.naver.com/"}, timeout=6)
                for item in res.json().get("items") or []:
                    code, board = str(item.get("code") or ""), item.get("typeCode")
                    if item.get("nationCode") != "KOR" or board not in ("KOSPI", "KOSDAQ") or not re.match(r"^\d{6}$", code): continue
                    sym = code + (".KS" if board == "KOSPI" else ".KQ")
                    seen.add(sym); rows.append({"sym": sym, "name": "", "ko": item.get("name") or "", "exch": board, "type": "EQUITY"})
                    if len(rows) >= 8: break
            except Exception as e: print(f"[market] 국내 종목 이름 찾기 실패: {e}")
        for sym, ko in names.items():  # 미리 받아 둔 미국 종목의 한글 이름에서 찾는다
            if q in ko and sym not in seen:
                seen.add(sym); rows.append({"sym": sym, "name": "", "ko": ko, "exch": "", "type": ""})
                if len(rows) >= (14 if wide else 10): break
    else:
        res = SESSION.get("https://query1.finance.yahoo.com/v1/finance/search", params={"q": q, "quotesCount": 16 if wide else 10, "newsCount": 0}, timeout=10)
        res.raise_for_status()
        for item in res.json().get("quotes") or []:
            sym, kind = item.get("symbol") or "", item.get("quoteType")
            if sym in seen: continue
            if wide:
                if kind not in SEARCH_TYPES or not RE_ANY_SYMBOL.match(sym): continue
            else:
                if research and kind in ("EQUITY", "ETF") and RE_KR_TICKER.fullmatch(sym):
                    rows.append({"sym": sym, "name": item.get("longname") or item.get("shortname") or "", "ko": "", "exch": sym[-2:], "type": kind})
                    seen.add(sym)
                    continue
                if kind not in ("EQUITY", "ETF", "INDEX") or not RE_SYMBOL.match(sym): continue
                if kind != "INDEX" and item.get("exchange") not in US_EXCHANGES: continue
            seen.add(sym)
            rows.append({"sym": sym, "name": item.get("longname") or item.get("shortname") or "", "ko": names.get(ticker_key(sym), "") if kind in ("EQUITY", "ETF") and RE_SYMBOL.match(sym) and "." not in sym else "", "exch": item.get("exchDisp") or "", "type": kind})
    if len(SEARCH_CACHE) > 500: SEARCH_CACHE.clear()
    SEARCH_CACHE[key] = (time.time(), rows)
    return {"rows": rows}
