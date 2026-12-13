"""Tradytics 옵션 페이지와 일일 한도."""
from options.providers.tradytics_chain import assemble_chain
from options.providers.tradytics_volatility import uses_percent
from options.providers.tradytics_pages import fetch_pages
import time
from datetime import datetime


import secret_vault
from options.ny_time import _ny_now, _ny_ts
from options.quota import OPT_SRC
from options.sessions import NY_CLOSE, _md_session
from options.trading_days import _us_step
from options.values import OptSkip
from options.providers.tradytics_client import _trady_get

def _opt_tradytics(code, roots):
    key = secret_vault.get_secret("tradytics_key")
    if not key: raise OptSkip("열쇠 없음")
    st = OPT_SRC["tradytics"]
    if time.time() < st["pause"]: raise OptSkip(st["error"] or "쉬는 중")
    if st.get("day_left") is not None and st["day_left"] < 2: raise OptSkip("오늘 남은 횟수 " + str(st["day_left"]))
    rows, cut, as_of = fetch_pages(code, key, _trady_get)
    pct = uses_percent(rows)
    chain, spot, last = assemble_chain(code, roots, rows, pct)
    day = (as_of or last)[:10]
    try: session = datetime.strptime(day, "%Y-%m-%d").date()
    except ValueError: session = _us_step(_ny_now().date(), -1)
    note = "직전 장 마감" + (" · 하루 한도로 만기 일부만 (" + cut + ")" if cut else "")
    return {"chain": chain, "spot": spot, "when": _ny_ts(session, NY_CLOSE), "session": session, "live": False, "next": _md_session()[1], "note": note}
