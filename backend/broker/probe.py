"""토스 연결 시험 경로."""
from fastapi import APIRouter

from broker.client import get
from broker.errors import TossError
from broker.limits import DOC_LIMIT
from broker.quota import GROUPS
from broker.tokens import token

router = APIRouter()

@router.post("/test")
def test():
    """연결 시험: 토큰 → 현재가(005930·AAPL) → 미국 장 운영 시간. 어느 단계에서 막혔는지와 할 일을 알려 준다"""
    out = {"ok": False}
    try:
        token()
        prices = get("/api/v1/prices", {"symbols": "005930,AAPL"}) or []
        out["prices"] = [{"symbol": p.get("symbol"), "price": p.get("lastPrice"), "currency": p.get("currency"), "at": p.get("timestamp")} for p in prices if isinstance(p, dict)]
        cal = get("/api/v1/market-calendar/US") or {}
        today = cal.get("today") or {}
        out["us_today"] = {"date": today.get("date"), **{k: today.get(k) for k in ("dayMarket", "preMarket", "regularMarket", "afterMarket")}}
        out["ok"] = True
    except TossError as e:
        out.update(step=e.step, code=e.code, message=e.message, hint=e.tip)
    out["limits"] = {name: {"doc": DOC_LIMIT.get(name), "seen": g["seen"] or None} for name, g in GROUPS.items()}
    return out
