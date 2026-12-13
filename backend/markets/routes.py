"""시세·지도·테이프 API."""
from fastapi import APIRouter

from markets.heatmap import MAP
from markets.names import with_korean
from markets.quotes import QUOTES, SERIES
from markets.sectors import SECTOR
from markets.tape_kr import TAPE_KR
from markets.tape_us import TAPE
from markets.universe import MARKETS

router = APIRouter()

@router.get("/quotes")
def get_quotes(tf: str = "5m"):
    quotes = QUOTES.get() or {}
    series = (SERIES[tf].get() or {}) if tf in SERIES else None
    groups = []
    for title, items in MARKETS:
        rows = []
        for sym, name, kind in items:
            q = quotes.get(sym)
            if not q or q["price"] is None: continue
            spark = q["spark"] if series is None else series.get(sym, [])
            rows.append({"sym": sym, "name": name, "kind": kind, "price": q["price"], "prev": q["prev"], "spark": spark})
        groups.append({"title": title, "rows": rows})
    return {"ts": QUOTES.ts, "groups": groups}


@router.get("/sectors")
def get_sectors():
    return {"ts": SECTOR.ts, "rows": SECTOR.get() or []}


@router.get("/map")
def get_map():
    return {"ts": MAP.ts, "rows": with_korean(MAP.get() or [])}


@router.get("/tape")
def get_tape(mkt: str = ""):
    if mkt == "kr": return dict(TAPE_KR.get() or {"source": None, "rows": [], "open_today": None, "ts": None}, stale=TAPE_KR.stale())  # 국내 체결 테이프의 기준값 (10-28). 화면은 open_today·rows 만 쓴다 — ts(셈한 시각)·stale(마지막 받기가 실패했으면 {error, saved: 옛 값을 받은 시각 — 한 번도 못 받았으면 None}, 아니면 None)은 더한 칸
    return TAPE.get() or {"source": None, "rows": []}
