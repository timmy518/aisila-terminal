"""FINRA 공매도 거래량."""
from datetime import datetime, timedelta, timezone

from research.finra_file import _finra_text
from research.workers import STOCK_POOL

def finra_short_volume(sym, count=15):
    today = datetime.now(timezone(timedelta(hours=-4))).date()
    days = [d for d in (today - timedelta(days=i) for i in range(0, 30)) if d.weekday() < 5][:count + 3]
    texts = list(STOCK_POOL.map(lambda d: _finra_text(d.strftime("%Y%m%d")), days))
    out, needle = [], f"|{sym.replace('-', '/')}|"
    for d, text in zip(days, texts):
        at = text.find(needle) if text else -1
        if at < 0: continue
        line = text[text.rfind("\n", 0, at) + 1:text.find("\n", at) if text.find("\n", at) > 0 else None].strip().split("|")
        try: out.append({"date": d.isoformat(), "short": float(line[2]), "total": float(line[4])})
        except (IndexError, ValueError): continue
    return list(reversed(out[:count]))
