"""Alpaca 옵션 스냅샷과 계약 조회."""
from options.providers.alpaca_spot import fetch_spot
from options.providers.alpaca_interest import fetch_contracts
from options.providers.alpaca_snapshots import fetch_snapshots
import time

import secret_vault
from options.catalog import OPT_ROOTS
from options.contracts import _opt_parse_occ_symbol
from options.ny_time import _ny_ts
from options.quota import OPT_SRC
from options.sessions import NY_CLOSE, _live_session
from options.values import OptSkip, _f, _i
from options.providers.alpaca_client import _alpaca_get

def _opt_alpaca(code, roots):
    kid, sec = secret_vault.get_secret("alpaca_key_id"), secret_vault.get_secret("alpaca_secret")
    if not (kid and sec): raise OptSkip("열쇠 없음")
    st = OPT_SRC["alpaca"]
    if time.time() < st["pause"]: raise OptSkip(st["error"] or "쉬는 중")
    if code in OPT_ROOTS: raise OptSkip("지수 옵션은 안 다룸")
    head = {"APCA-API-KEY-ID": kid, "APCA-API-SECRET-KEY": sec}
    session, live, nxt = _live_session()
    snaps = fetch_snapshots(code, head, _alpaca_get)
    oi = fetch_contracts(code, head, _alpaca_get)
    spot = fetch_spot(code, head, _alpaca_get)
    chain, days, day = {}, set(), session.isoformat()
    for osym, snap in snaps.items():
        key = _opt_parse_occ_symbol(osym)
        if not key or key[0] not in roots or not isinstance(snap, dict): continue
        q, t, bar, g = (snap.get(k) or {} for k in ("latestQuote", "latestTrade", "dailyBar", "greeks"))
        o = oi.get(osym)
        if o and o[1]: days.add(o[1])
        chain[key] = [key[3], _f(q.get("bp")) or 0.0, _f(q.get("ap")) or 0.0, _f(t.get("p")) or 0.0, (_i(bar.get("v")) or 0) if str(bar.get("t") or "")[:10] == day else 0,
                      o[0] if o else None, _f(snap.get("impliedVolatility")), _f(g.get("delta")), _f(g.get("gamma")), _f(g.get("theta")), _f(g.get("vega"))]
    note = "참고 호가(indicative) · 15분 지연 체결" + (" · 미결제약정 " + max(days) + " 기준" if days else "")
    return {"chain": chain, "spot": spot, "when": time.time() if live else _ny_ts(session, NY_CLOSE), "session": session, "live": live, "next": nxt, "note": note}
