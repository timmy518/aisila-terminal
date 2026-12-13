"""랩 Yahoo 일봉."""
import time

import requests

from series_lab.observations import series
from series_lab.request import BROWSER

def src_yahoo(code):
    """Yahoo 차트: 지수·종목·환율·원자재·크립토의 일봉 전체 기간 (시가·고가·저가·종가·거래량)."""
    res = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{requests.utils.quote(code, safe='^=.-')}",
                       params={"period1": -2208988800, "period2": int(time.time()), "interval": "1d"}, headers=BROWSER, timeout=40)
    body = res.json().get("chart") or {}
    if not body.get("result"): raise LookupError((body.get("error") or {}).get("description") or "Yahoo에 없는 코드")
    out = body["result"][0]
    meta, quote = out["meta"], out["indicators"]["quote"][0]
    rows = [(ts // 86400, o, h, l, c, vol) for ts, o, h, l, c, vol in zip(out.get("timestamp") or [], quote["open"], quote["high"], quote["low"], quote["close"], quote["volume"]) if c is not None]
    if not rows: raise LookupError("Yahoo에 값이 없음")
    rows = list({r[0]: r for r in rows}.values())  # 같은 날짜가 두 번 오면 뒤의 것
    return series(f"yahoo:{code}", meta.get("longName") or meta.get("shortName") or code, [r[0] for r in rows], [r[4] for r in rows], meta.get("currency") or "",
                  {"o": [r[1] if r[1] is not None else r[4] for r in rows], "h": [r[2] if r[2] is not None else r[4] for r in rows],
                   "l": [r[3] if r[3] is not None else r[4] for r in rows], "vol": [r[5] or 0 for r in rows]})
