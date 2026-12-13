"""토스 미국 보조 시세."""
from broker.client import get
from broker.hours import hours_of
from broker.response import iso_ms
from broker.us_state import US, US_BATCH

def us_rest(syms):
    """현재가 조회 한 바퀴 (200종목씩): 체결 시각이 새로워졌고 아는 장 구간 안인 것만 [(종목, 가격, 장 구분, 시각 ms)]"""
    out, got = [], 0
    for i in range(0, len(syms), US_BATCH):
        for p in get("/api/v1/prices", {"symbols": ",".join(s.replace("-", ".") for s in syms[i:i + US_BATCH])}) or []:
            got += 1
            sym, ms = str(p.get("symbol") or "").replace(".", "-"), iso_ms(p.get("timestamp"))
            try: price = float(p.get("lastPrice"))
            except (TypeError, ValueError): continue
            hours = hours_of(ms / 1000) if ms else None
            if not (price > 0) or hours is None or US["last"].get(sym) == ms: continue
            US["last"][sym] = ms
            out.append((sym, price, hours, ms))
    US["rest_syms"], US["missing"] = len(syms), len(syms) - got
    return out
