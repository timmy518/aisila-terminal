"""국내 지도 등락률과 시세 선택."""
import time

import toss
from kmap.clock import _kr_open, _ms_day, _today
from kmap.state import LIVE, TOSS_LAST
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
        price, d1, day, prev_x, naver_ms = (tuple(q) + (None, None, "", None, 0)[len(q):])[:5]  # (옛 보관 값은 3칸)
        series = hist.get(s["sym"] + tail) or []
        # 오늘 기준 전일 종가 (11-06): 네이버 마지막 거래일이 오늘이면 가격 − 전일 대비 금액(없으면 가격÷(1+1D)), 오늘 거래가 아직 없으면(장 전) 그 가격이 곧 전일 종가
        if price and day == today: prev = prev_x or (price / (1 + d1 / 100) if d1 is not None and d1 > -100 else None)
        else: prev = price or None
        base = [c for d, c in series if d < today]  # 오늘을 뺀 앞날 종가들 — 오늘 기준 5D·20D (화면이 체결로 칸을 고칠 때도)
        tl, t, ref = TOSS_LAST.get(s["sym"]), naver_ms or 0, day
        # 토스 값은 지금 살아 있을 때만 쓴다 (11-06 검토: 토스가 멈추거나 받는 화면이 없으면 그날 마지막 토스 값으로 굳었다) —
        # 장 시간 · 지도 줄을 받는 화면 있음 · 그 종목이 실시간 연결로 받는 중이거나 현재가 조회가 방금 성공 · 오늘 체결 · 네이버 마지막 체결보다 새것
        if tl and prev and live and receiving and (s["sym"] in ws or rest_ok) and _ms_day(tl[1]) == today and tl[1] >= (naver_ms or 0):
            price, t = tl[0], tl[1]
        if live and price and prev:  # 장중(평일 08~20시)엔 모든 칸을 오늘 기준으로 — 장 전 08~09시에 오늘 체결이 없는 칸은 0.00% (어제 등락과 섞이지 않게, 검토 지적)
            d1, ref = (price / prev - 1) * 100, today
        closes = [c for d, c in series if not ref or d < ref]  # 기준일(가격의 거래일)을 뺀 앞날 종가들
        chg = lambda k: round((price / closes[-k] - 1) * 100, 2) if price and len(closes) >= k and closes[-k] else None
        rows.append({**{k: s[k] for k in ("sym", "name", "sector", "ind", "cands", "cap")}, "w": round(s["cap"] / total * 100, 4),
                     "price": price, "d1": None if d1 is None else round(d1, 2), "d5": chg(5), "d20": chg(20),
                     "b1": prev, "b5": base[-5] if len(base) >= 5 and base[-5] else None, "b20": base[-20] if len(base) >= 20 and base[-20] else None, "t": t})
    return rows
