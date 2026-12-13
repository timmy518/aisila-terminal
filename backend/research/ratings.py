"""TipRanks 조회·요청 API."""
import time

from fastapi import APIRouter, HTTPException

from research.nasdaq import nasdaq_symbol
from research.symbols import clean_symbol
from research.tipranks import TIPRANKS, TIPRANKS_TTL, tipranks_key, tipranks_tool

router = APIRouter()

@router.get("/tipranks")
def tipranks_status():
    """열쇠가 있는지와 이번 달 호출 현황. 이 조회는 한도에 들지 않는다"""
    key, now = tipranks_key(), time.time()
    if not key: return {"enabled": False}
    if now - TIPRANKS["usage_ts"] > 60:
        TIPRANKS["usage_ts"] = now
        try: TIPRANKS["usage"], TIPRANKS["error"] = tipranks_tool("get_my_usage", {}, key), None
        except Exception as e: TIPRANKS["error"] = f"{type(e).__name__}: {e}"[:200]
    return {"enabled": True, "usage": TIPRANKS["usage"], "error": TIPRANKS["error"]}


@router.get("/stock/{sym}/tipranks")
def get_tipranks_ratings(sym: str):
    """이미 받아 둔 목록만 돌려준다 (TipRanks를 부르지 않는다)"""
    hit = TIPRANKS["cache"].get(clean_symbol(sym))
    if hit and time.time() - hit["ts"] < TIPRANKS_TTL: return {"rows": hit["rows"], "ts": hit["ts"]}
    return {"rows": None}


@router.post("/stock/{sym}/tipranks")
def fetch_tipranks_ratings(sym: str):
    """화면의 버튼. 받아 둔 것이 없을 때만 TipRanks를 1회 부른다"""
    sym, key = clean_symbol(sym), tipranks_key()
    if not key: raise HTTPException(status_code=400, detail="TipRanks 열쇠가 설정되지 않았습니다 (data/settings.json의 tipranks_api_key)")
    with TIPRANKS["lock"]:  # 버튼을 연달아 눌러도 한 번만 부른다
        hit = TIPRANKS["cache"].get(sym)
        if not hit or time.time() - hit["ts"] >= TIPRANKS_TTL:
            try: rows = tipranks_tool("get_recent_analyst_ratings", {"ticker": nasdaq_symbol(sym)}, key)
            except Exception as e: raise HTTPException(status_code=502, detail=str(e)[:200])
            hit = TIPRANKS["cache"][sym] = {"rows": rows if isinstance(rows, list) else [], "ts": int(time.time())}
            TIPRANKS["usage_ts"] = 0.0  # 남은 횟수를 다시 읽게 한다
            for old in [s for s, h in TIPRANKS["cache"].items() if time.time() - h["ts"] >= TIPRANKS_TTL]: del TIPRANKS["cache"][old]
    return {"rows": hit["rows"], "ts": hit["ts"]}
