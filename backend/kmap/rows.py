"""국내 지도 등락률과 시세 선택."""
from kmap.quote_choice import choose_quote
import time

import toss
from kmap.clock import _kr_open, _today
from kmap.state import LIVE
from kmap.viewers import _receiving


def map_rows(stocks, tail, quotes, hist):
    total = sum(s["cap"] for s in stocks) or 1.0
    today, live, receiving = _today(), _kr_open(), _receiving()
    try: ws = toss.kr_live_codes()
    except Exception: ws = set()
    rest_ok = time.time() - LIVE["ok_at"] < 15  # 현재가 조회가 15초 안에 성공했다
    rows = []
    for s in stocks:
        q = quotes.get(s["sym"]) or ()
        price, prev, d1, ref, t = choose_quote(s["sym"], q, today, live, receiving, ws, rest_ok)
        series = hist.get(s["sym"] + tail) or []
        base = [c for d, c in series if d < today]  # 오늘 이전 종가만 사용한다.
        closes = [c for d, c in series if not ref or d < ref]  # 기준일(가격의 거래일)을 뺀 앞날 종가들
        chg = lambda k: round((price / closes[-k] - 1) * 100, 2) if price and len(closes) >= k and closes[-k] else None
        rows.append({**{k: s[k] for k in ("sym", "name", "sector", "ind", "cands", "cap")}, "w": round(s["cap"] / total * 100, 4),
                     "price": price, "d1": None if d1 is None else round(d1, 2), "d5": chg(5), "d20": chg(20),
                     "b1": prev, "b5": base[-5] if len(base) >= 5 and base[-5] else None, "b20": base[-20] if len(base) >= 20 and base[-20] else None, "t": t})
    return rows
