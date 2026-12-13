"""옵션 만기별 콜·풋 정렬."""
import time
from datetime import datetime

from options.catalog import OPT_NAMES
from options.expiration_rows import option_row
from options.ny_time import _ny_ts
from options.sessions import NY_CLOSE


def active_expirations(chain, used):
    now, gone, expiries = time.time(), {}, {}
    for key, r in chain.items():
        if key[1] not in gone: gone[key[1]] = _ny_ts(datetime.strptime(key[1], "%Y-%m-%d").date(), NY_CLOSE) <= now
        if gone[key[1]]: continue  # 끝난 만기(그날 16:00 ET 지남) — 직전 장 자료에는 그날·그 뒤 끝난 만기가 들어 있다 (예전 CBOE 체인도 장이 끝나면 그날 만기를 뺐다)
        row = option_row(r)
        expiries.setdefault(key[1], {"C": [], "P": []})[key[2]].append(row)
    if not expiries: raise RuntimeError("남은 만기가 없음 (" + OPT_NAMES[used] + ")")
    exps = [{"date": day, "calls": sorted(v["C"]), "puts": sorted(v["P"])} for day, v in sorted(expiries.items())]
    return exps
