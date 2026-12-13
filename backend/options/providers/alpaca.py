"""Alpaca 옵션 스냅샷과 계약 조회."""
import time
from datetime import timedelta
from urllib.parse import quote

import secret_vault
from markets.http import SESSION
from options.catalog import OPT_ROOTS
from options.contracts import _opt_parse_occ_symbol
from options.ny_time import _ny_now, _ny_ts
from options.quota import OPT_SRC
from options.sessions import NY_CLOSE, _live_session
from options.values import OptSkip, _f, _i, _opt_err

ALPACA_DATA, ALPACA_TRADE = "https://data.alpaca.markets", "https://paper-api.alpaca.markets"


def _alpaca_get(url, params, head):
    st = OPT_SRC["alpaca"]
    st["calls"] += 1
    res = SESSION.get(url, params=params, headers=head, timeout=40)
    if res.status_code == 429:
        st["pause"] = time.time() + 60
        raise RuntimeError("분당 한도 (429)")
    if res.status_code in (401, 403):
        st["pause"] = time.time() + 1800
        raise RuntimeError("열쇠가 맞지 않음 (HTTP " + str(res.status_code) + ")")
    if res.status_code in (404, 422): raise OptSkip("그 종목을 안 다룸 (HTTP " + str(res.status_code) + ")")
    res.raise_for_status()
    body = res.json()
    return body if isinstance(body, dict) else {}


def _opt_alpaca(code, roots):
    kid, sec = secret_vault.get_secret("alpaca_key_id"), secret_vault.get_secret("alpaca_secret")
    if not (kid and sec): raise OptSkip("열쇠 없음")
    st = OPT_SRC["alpaca"]
    if time.time() < st["pause"]: raise OptSkip(st["error"] or "쉬는 중")
    if code in OPT_ROOTS: raise OptSkip("지수 옵션은 안 다룸")
    head = {"APCA-API-KEY-ID": kid, "APCA-API-SECRET-KEY": sec}
    session, live, nxt = _live_session()
    snaps, token = {}, None
    for _ in range(200):  # 한 번에 1,000계약 — 큰 체인(SPY 1만여 계약)도 수십 번이면 끝난다
        params = {"feed": "indicative", "limit": 1000}
        if token: params["page_token"] = token
        body = _alpaca_get(ALPACA_DATA + "/v1beta1/options/snapshots/" + quote(code), params, head)
        snaps.update(body.get("snapshots") or {})
        token = body.get("next_page_token")
        if not token: break
    if not snaps: raise OptSkip("그 종목 옵션 없음")
    today = _ny_now().date()
    oi, token = {}, None
    for _ in range(50):  # 미결제약정은 계약 목록에만 있다 — 날짜를 안 주면 이번 주 만기만 오므로 앞뒤를 준다
        params = {"underlying_symbols": code, "status": "active", "expiration_date_gte": today.isoformat(), "expiration_date_lte": (today + timedelta(days=1500)).isoformat(), "limit": 10000}
        if token: params["page_token"] = token
        body = _alpaca_get(ALPACA_TRADE + "/v2/options/contracts", params, head)
        for c in body.get("option_contracts") or []:
            if isinstance(c, dict): oi[str(c.get("symbol") or "")] = (_i(c.get("open_interest")), str(c.get("open_interest_date") or ""))
        token = body.get("next_page_token")
        if not token: break
    spot = None
    try:
        s = _alpaca_get(ALPACA_DATA + "/v2/stocks/" + quote(code) + "/snapshot", {"feed": "iex"}, head)
        spot = _f((s.get("latestTrade") or {}).get("p")) or _f((s.get("dailyBar") or {}).get("c"))
    except Exception as e: print("[market] Alpaca 기초자산 값 실패: " + _opt_err(e))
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
