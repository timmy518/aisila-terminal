"""국내 지도 종목 API."""
from fastapi import APIRouter

from kmap.clock import _kr_open
from kmap.coverage import _live_info
from kmap.history import yahoo_daily
from kmap.membership_cache import cons_of, ensure_cons
from kmap.naver import naver_quotes
from kmap.quote_cache import HIST, QUOTES, _cached, _fresh_if_changed
from kmap.rows import map_rows
from kmap.sector_cache import ensure_sectors
from kmap.sector_source import SECT
from kmap.selection import _basis, pick
from kmap.values import INDEXES
from kmap.watch import _note_view

router = APIRouter()

@router.get("/kmap")
def get_kmap(idx: str = "k200"):
    """한국 지도 자료. rows: sym(종목코드)·name·sector·ind·cands(업종 후보: 대분류·중분류·종목 수·시가총액 합)·w(지도 종목 시가총액 합 안 비중 %)·cap·price·d1·d5·d20
    basis: 명단이 실제 구성 종목인지(kind real — 출처·기준일·운용사 명단 수 listed·그린 수 n) 시가총액 근사인지(kind approx — 까닭 why)"""
    if idx not in INDEXES: idx = "k200"
    mkt, n, label, tail = INDEXES[idx]
    ensure_sectors()
    ensure_cons(idx)  # 실제 구성 종목 (운용사 ETF 구성 종목 — 못 받으면 받아 둔 명단, 그것도 없으면 시가총액 근사)
    head = {"idx": idx, "label": label, "n": n, "building": SECT["busy"], "progress": SECT["progress"], "error": SECT["error"]}
    if not SECT["data"]: return dict(head, rows=[], ts=0)
    real = cons_of(idx)
    stocks = pick(idx, real)
    _note_view(idx, stocks, tail)  # 장중 실시간 (11-06): 토스 실시간 연결에 더할 종목 · 현재가 조회
    codes = [s["sym"] for s in stocks]
    _fresh_if_changed(idx, codes)
    q_at, quotes = _cached(QUOTES, idx, 10 if _kr_open() else 1800, lambda: naver_quotes(codes))
    _, hist = _cached(HIST, idx, 3 * 3600, lambda: yahoo_daily([c + tail for c in codes]))
    quotes, hist = quotes or {}, hist or {}
    rows = map_rows(stocks, tail, quotes, hist)
    return dict(head, rows=rows, ts=q_at, sectors_ts=SECT["data"].get("ts"), live=_kr_open(), toss=_live_info(stocks), basis=_basis(idx, real, stocks))
