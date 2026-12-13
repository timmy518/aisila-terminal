"""미국 공매도 잔고·거래량."""
from research.finra import finra_short_volume
from research.nasdaq import nasdaq_api, nasdaq_symbol
from research.values import _num, _us_date

def load_stock_short(sym):
    table = []
    try:
        d = nasdaq_api(f"quote/{nasdaq_symbol(sym)}/short-interest?assetClass=stocks") or {}
        for r in ((d.get("shortInterestTable") or {}).get("rows") or [])[:12]:
            table.append({"date": _us_date(r.get("settlementDate")), "shares": _num(r.get("interest")), "avgVolume": _num(r.get("avgDailyShareVolume")), "days": _num(r.get("daysToCover"))})
    except Exception as e:
        print(f"[market] {sym} 공매도 잔고 추이 실패: {type(e).__name__}")
    return {"table": list(reversed(table)), "daily": finra_short_volume(sym)}
