"""Tradytics 옵션 페이지와 일일 한도."""
import time
from datetime import datetime


import secret_vault
from options.contracts import _opt_key, _opt_parse_occ_symbol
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
    rows, cursor, cut, as_of = [], None, "", ""
    for _ in range(80):  # 한 번에 1,000계약 · 부르는 사이 12.5초 — 큰 체인은 몇 분 걸린다
        params = {"symbol": code, "limit": 1000, "apiKey": key}
        if cursor: params["cursor"] = cursor
        try: body = _trady_get(params)
        except RuntimeError as e:
            if not rows: raise
            cut = str(e)  # 받은 데까지는 쓴다 (만기 앞쪽부터 온다)
            break
        data, meta = body.get("data"), body.get("meta") if isinstance(body.get("meta"), dict) else {}
        items = data if isinstance(data, list) else ((data.get("contracts") or data.get("rows") or []) if isinstance(data, dict) else [])
        rows += [r for r in items if isinstance(r, dict)]
        as_of = str(meta.get("as_of") or as_of)
        page = body.get("pagination") if isinstance(body.get("pagination"), dict) else {}
        cursor = body.get("next_cursor") or meta.get("next_cursor") or page.get("next_cursor") or (data.get("next_cursor") if isinstance(data, dict) else None)
        if not cursor or not items: break
    ivs = sorted(v for v in (_f(r.get("iv")) for r in rows) if v)
    pct = bool(ivs) and ivs[len(ivs) // 2] > 3  # IV 를 %로 주면(중간값이 300 을 넘으면) 소수로 바꾼다
    chain, spot, last = {}, None, ""
    for r in rows:
        key = _opt_parse_occ_symbol(r.get("contract"))
        if not key:  # 계약 코드가 없거나 다른 꼴이면 만기·종류·행사가로
            try:
                y, mo, d = str(r.get("expiry") or "")[:10].split("-")
                side, strike = str(r.get("type") or "")[:1].upper(), _f(r.get("strike"))
                if side in ("C", "P") and strike and len(y) == 4: key = _opt_key(code, y[2:], mo.zfill(2), d.zfill(2), side, strike)
            except ValueError: key = None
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
