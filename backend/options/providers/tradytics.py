"""Tradytics 옵션 페이지와 일일 한도."""
from options.providers.tradytics_contracts import contract_key
from options.providers.tradytics_volatility import uses_percent
from options.providers.tradytics_pages import fetch_pages
import time
from datetime import datetime


import secret_vault
from options.ny_time import _ny_now, _ny_ts
from options.quota import OPT_SRC
from options.sessions import NY_CLOSE, _md_session
from options.trading_days import _us_step
from options.values import OptSkip, _f, _i
from options.providers.tradytics_client import _trady_get

def _opt_tradytics(code, roots):
    key = secret_vault.get_secret("tradytics_key")
    if not key: raise OptSkip("열쇠 없음")
    st = OPT_SRC["tradytics"]
    if time.time() < st["pause"]: raise OptSkip(st["error"] or "쉬는 중")
    if st.get("day_left") is not None and st["day_left"] < 2: raise OptSkip("오늘 남은 횟수 " + str(st["day_left"]))
    rows, cut, as_of = fetch_pages(code, key, _trady_get)
    pct = uses_percent(rows)
    chain, spot, last = {}, None, ""
    for r in rows:
        key = contract_key(code, r)
        if not key or key[0] not in roots: continue
        iv = _f(r.get("iv"))
        chain[key] = [key[3], _f(r.get("bid")) or 0.0, _f(r.get("ask")) or 0.0, _f(r.get("last")) or 0.0, _i(r.get("volume")), _i(r.get("open_interest")),
                      iv / 100 if iv is not None and pct else iv, _f(r.get("delta")), _f(r.get("gamma")), _f(r.get("theta")), _f(r.get("vega"))]
        spot = spot or _f(r.get("underlying_price"))
        last = max(last, str(r.get("updated_at") or "")[:10])
    day = (as_of or last)[:10]
    try: session = datetime.strptime(day, "%Y-%m-%d").date()
    except ValueError: session = _us_step(_ny_now().date(), -1)
    note = "직전 장 마감" + (" · 하루 한도로 만기 일부만 (" + cut + ")" if cut else "")
    return {"chain": chain, "spot": spot, "when": _ny_ts(session, NY_CLOSE), "session": session, "live": False, "next": _md_session()[1], "note": note}
