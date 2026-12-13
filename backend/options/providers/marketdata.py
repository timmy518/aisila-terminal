"""MarketData.app 옵션 조회."""
import re
import time
from datetime import datetime
from urllib.parse import quote

import secret_vault
from markets.hours import KST
from markets.http import SESSION
from options.contracts import _opt_parse_occ_symbol
from options.quota import OPT_SRC, _md_budget
from options.sessions import _md_session
from options.trading_days import _us_step
from options.values import OptSkip, _f, _i

def _opt_marketdata(code, roots):
    tok = secret_vault.get_secret("marketdata_token")
    if not tok and code != "AAPL": raise OptSkip("열쇠 없음")
    st = OPT_SRC["marketdata"]
    if time.time() < st["pause"]: raise OptSkip(st["error"] or "쉬는 중")
    session, nxt = _md_session()
    head = {"Authorization": "Bearer " + tok} if tok else {}
    asked = set()
    for _ in range(6):
        asked.add(session)
        st["calls"] += 1
        res = SESSION.get("https://api.marketdata.app/v1/options/chain/" + quote(code) + "/", params={"date": session.isoformat(), "expiration": "all"}, headers=head, timeout=90)
        used = _md_budget(res) if tok else None
        try: body = res.json()
        except ValueError: body = None
        body = body if isinstance(body, dict) else {}
        # 오류 본문은 재조회할 거래일 판정에만 쓰고 상태와 로그에 싣지 않는다.
        msg = str(body.get("errmsg") or "")[:160]
        if res.status_code in (200, 203) and body.get("s") == "ok":  # 203 = 그쪽 캐시가 준 것(200 과 같다)
            got = _md_parse(body, roots)
            n = len(body.get("optionSymbol") or [])
            if used and used > max(10, 3 * (n // 1000 + 1)):  # 문서(계약 1,000개당 1크레딧)보다 훨씬 많이 들면 초기화까지 쉰다 — 몇 번 만에 하루치를 다 쓰지 않게
                st["pause"] = (st.get("reset") or nxt) if (st.get("reset") or 0) > time.time() else nxt
                st["error"] = "크레딧이 문서보다 많이 듦 (계약 " + str(n) + "개에 " + str(used) + ") — 초기화까지 쉼"
            got.update(session=session, live=False, next=nxt, note="직전 장 마감 · 미결제약정은 그 전 거래일 정산")
            return got
        if res.status_code == 402 and "latest available is" in msg:  # 아직 안 열린 날 — 그쪽이 알려 준 가장 새 날로 (오류 응답은 크레딧을 안 쓴다)
            m = re.search(r"latest available is (\d{4})-(\d{2})-(\d{2})", msg)
            day = datetime(int(m.group(1)), int(m.group(2)), int(m.group(3))).date() if m else None
            if day and day not in asked: session = day; continue
        if body.get("s") == "no_data" and "closed" in msg.lower():  # 미리 셀 수 없는 휴장일 — 하루 더 물러난다
            session = _us_step(session, -1)
            continue
        if res.status_code == 429:
            st["pause"] = st["reset"] if (st.get("reset") or 0) > time.time() else nxt
            raise RuntimeError("오늘 크레딧을 다 씀 — 미 동부 9:30(한국 " + datetime.fromtimestamp(st["pause"], KST).strftime("%H:%M") + ")에 다시")
        if res.status_code in (401, 403):
            st["pause"] = time.time() + 1800
            raise RuntimeError(f"열쇠가 맞지 않음 (HTTP {res.status_code})")
        if body.get("s") == "no_data" or res.status_code == 404: raise OptSkip(f"그 종목 옵션 없음 (HTTP {res.status_code})")
        raise RuntimeError(f"HTTP {res.status_code}")
    raise RuntimeError("열린 날짜를 찾지 못함")


def _md_parse(body, roots):
    """MarketData.app 체인(칸마다 배열) → {계약 열쇠: 11칸(빈 값은 None)} · 기초자산 값 · 자료 시각"""
    syms = body.get("optionSymbol") or []

    def at(k, i):
        v = body.get(k)
        return v[i] if isinstance(v, list) and i < len(v) else None
    chain, spot, when = {}, None, None
    for i, osym in enumerate(syms):
        key = _opt_parse_occ_symbol(osym)
        if not key or key[0] not in roots: continue
        chain[key] = [key[3], _f(at("bid", i)) or 0.0, _f(at("ask", i)) or 0.0, _f(at("last", i)) or 0.0, _i(at("volume", i)), _i(at("openInterest", i)),
                      _f(at("iv", i)), _f(at("delta", i)), _f(at("gamma", i)), _f(at("theta", i)), _f(at("vega", i))]
        spot = spot or _f(at("underlyingPrice", i))
        u = _f(at("updated", i))
        if u and (when is None or u > when): when = u
    return {"chain": chain, "spot": spot, "when": when}
