"""국내 공매도·대차 자료."""
from datetime import datetime

from markets.hours import KST
from research.kr_short_source import _kr_short_part

def _kr_short_ttl():
    """그날 값은 저녁에 들어온다(토스 문서 '일별 확정치는 해당 일자 저녁' · KRX 화면은 26-09-14부터 밤 10시 뒤).
    평일 15:30~24:00 은 30분, 그 밖엔 6시간 기억한다 — 들어오는 때를 놓치지 않으면서 토스를 아낀다"""
    now = datetime.now(KST)
    return 1800 if now.weekday() < 5 and now.hour * 60 + now.minute >= 15 * 60 + 30 else 6 * 3600


def _dec(v):
    """토스의 소수 글('512300', '0.0318') → 숫자. 없거나 못 읽으면 None"""
    if v is None or v == "": return None
    try: return float(v)
    except (TypeError, ValueError): return None


def load_kr_short(sym):
    code = sym[:6]
    shorts, why_short = _kr_short_part(f"/api/v1/stocks/{code}/short-selling")
    loans, why_lend = _kr_short_part(f"/api/v1/stocks/{code}/securities-lending")
    daily = sorted(({"date": r["date"], "vol": _dec(r.get("shortSellingVolume")), "amt": _dec(r.get("shortSellingAmount")),
                     "volRate": _dec(r.get("shortSellingVolumeRate")), "amtRate": _dec(r.get("shortSellingAmountRate"))} for r in shorts), key=lambda r: r["date"])
    lend = sorted(({"date": r["date"], "exec": _dec(r.get("executionQuantity")), "repay": _dec(r.get("repaymentQuantity")),
                    "bal": _dec(r.get("balanceQuantity")), "balAmt": _dec(r.get("balanceAmount"))} for r in loans), key=lambda r: r["date"])
    newest = max(shorts, key=lambda r: r["date"]) if shorts else {}
    return {"kr": True, "src": "toss", "daily": daily, "lend": lend, "updated": str(newest.get("updatedAt") or ""),
            "why": {"short": why_short, "lend": why_lend}}
