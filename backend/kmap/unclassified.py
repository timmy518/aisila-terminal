"""업종 밖 종목의 시가총액 추정."""
import toss
from kmap.values import _num


def outside_caps(universe, members, progress):
    extra = {}  # 섹터에 없는 종목: 발행주식수 × 현재가 (200개씩)
    missing = [sym for mkt in universe for sym in universe[mkt] if sym not in members]
    for i in range(0, len(missing), 200):
        progress["progress"] = f"섹터 밖 종목 시가총액 {i}/{len(missing)}"
        chunk = ",".join(missing[i:i + 200])
        shares = {str(r.get("symbol")): _num(r.get("sharesOutstanding")) for r in (toss.get("/api/v1/stocks", {"symbols": chunk}) or [])}
        for r in toss.get("/api/v1/prices", {"symbols": chunk}) or []:
            sym = str(r.get("symbol"))
            if shares.get(sym) and _num(r.get("lastPrice")): extra[sym] = shares[sym] * _num(r.get("lastPrice"))
    return extra
