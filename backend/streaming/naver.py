"""국내 지수·종목 실시간 조회."""
import calendar
import re
import time

from markets.http import SESSION
from markets.instruments import RE_KR_TICKER
from streaming.trades import _watched

N_INDEX = {"^KS11": "KOSPI", "^KQ11": "KOSDAQ"}
RE_NAVER_TIME = re.compile(r"(\d{4})-(\d\d)-(\d\d)T(\d\d):(\d\d):(\d\d)")


def _naver_once(P):
    syms = [s for s in _watched() if s in N_INDEX or RE_KR_TICKER.match(s)]
    groups = (("stock", {s[:6]: s for s in syms if s not in N_INDEX}), ("index", {N_INDEX[s]: s for s in syms if s in N_INDEX}))
    rows, now = [], time.time()
    for kind, group in groups:
        if not group: continue
        res = SESSION.get(f"https://polling.finance.naver.com/api/realtime/domestic/{kind}/{','.join(group)}", headers={"Referer": "https://m.stock.naver.com/"}, timeout=6)
        res.raise_for_status()
        for row in res.json().get("datas") or []:
            sym = group.get(row.get("itemCode"))
            try: price, vol = float(row.get("closePriceRaw") or 0), float(row.get("accumulatedTradingVolumeRaw") or 0)
            except (TypeError, ValueError): continue
            if not sym or not price: continue
            prev = P["last"].get(sym)
            if prev == (price, vol): continue
            P["last"][sym] = (price, vol)
            m = RE_NAVER_TIME.match(str(row.get("localTradedAt") or ""))
            at = min(now, calendar.timegm(tuple(map(int, m.groups()))) - 9 * 3600) if m else now
            rows.append((sym, price, int(at * 1000), max(0, vol - prev[1]) if prev and kind == "stock" else 0, "n"))
    return rows
