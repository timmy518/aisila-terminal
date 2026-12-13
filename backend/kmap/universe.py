"""국내 보통주 목록 조회."""
import toss


def common_stocks(progress):
    universe = {}
    for mkt in ("KOSPI", "KOSDAQ"):
        progress["progress"] = f"토스 {mkt} 종목 목록"
        rows = toss.get("/api/v1/stocks/all", {"market": mkt, "securityType": "STOCK", "commonShare": "true"}) or []
        universe[mkt] = {str(r["symbol"]): r.get("name") or r["symbol"] for r in rows if r.get("symbol")}
    return universe
