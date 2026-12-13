"""국내 지도 업종 구성."""
import time

import toss
from kmap.values import _num

SECT = {"data": None, "busy": False, "error": None, "tried": 0.0, "progress": ""}


def build_sectors():
    """토스 섹터 목록 → 대·중분류마다 구성 주식(국내) → 종목별 소속·시가총액. 코스피·코스닥 보통주 목록. 섹터에 없는 종목의 시가총액."""
    secs = (toss.get("/api/v1/sectors") or {}).get("sectors") or []
    by_id = {str(s.get("sectorId")): s for s in secs if s.get("sectorId") is not None}
    want = [s for s in secs if s.get("depth") in (0, 1)]
    members, sizes = {}, {}
    for i, s in enumerate(want):
        sid = str(s["sectorId"])
        SECT["progress"] = f"토스 섹터 {i + 1}/{len(want)}"
        stocks = (toss.get("/api/v1/sectors/" + sid + "/stocks", {"marketCountry": "KR"}) or {}).get("stocks") or []
        cap_sum = 0.0
        for st in stocks:
            sym = str(st.get("symbol") or "")
            if not sym: continue
            cap = _num(st.get("marketCapitalization"))
            m = members.setdefault(sym, {"name": st.get("name") or sym, "cap": cap, "d0": [], "d1": []})
            if cap and not m["cap"]: m["cap"] = cap
            m["d" + str(s["depth"])].append(sid)
            cap_sum += cap
        sizes[sid] = [len(stocks), cap_sum]
    universe = {}
    for mkt in ("KOSPI", "KOSDAQ"):
        SECT["progress"] = f"토스 {mkt} 종목 목록"
        rows = toss.get("/api/v1/stocks/all", {"market": mkt, "securityType": "STOCK", "commonShare": "true"}) or []
        universe[mkt] = {str(r["symbol"]): r.get("name") or r["symbol"] for r in rows if r.get("symbol")}
    extra = {}  # 섹터에 없는 종목: 발행주식수 × 현재가 (200개씩)
    missing = [sym for mkt in universe for sym in universe[mkt] if sym not in members]
    for i in range(0, len(missing), 200):
        SECT["progress"] = f"섹터 밖 종목 시가총액 {i}/{len(missing)}"
        chunk = ",".join(missing[i:i + 200])
        shares = {str(r.get("symbol")): _num(r.get("sharesOutstanding")) for r in (toss.get("/api/v1/stocks", {"symbols": chunk}) or [])}
        for r in toss.get("/api/v1/prices", {"symbols": chunk}) or []:
            sym = str(r.get("symbol"))
            if shares.get(sym) and _num(r.get("lastPrice")): extra[sym] = shares[sym] * _num(r.get("lastPrice"))
    sectors = {sid: {"name": by_id[sid].get("name") or sid, "depth": by_id[sid].get("depth"), "parent": str(by_id[sid].get("parentSectorId") or ""),
                     "n": sizes.get(sid, [0, 0])[0], "cap": sizes.get(sid, [0, 0])[1]} for sid in by_id}
    return {"ts": time.time(), "sectors": sectors, "members": members, "universe": universe, "extra_caps": extra}
