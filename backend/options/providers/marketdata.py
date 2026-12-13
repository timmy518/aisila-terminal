"""MarketData.app 옵션 조회."""
from options.providers.marketdata_dates import retry_day
from options.providers.marketdata_cost import check_cost
import time
from datetime import datetime
from urllib.parse import quote

import secret_vault
from markets.hours import KST
from markets.http import SESSION
from options.quota import OPT_SRC, _md_budget
from options.sessions import _md_session
from options.values import OptSkip
from options.providers.marketdata_rows import _md_parse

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
            check_cost(body, used, st, nxt)
            got.update(session=session, live=False, next=nxt, note="직전 장 마감 · 미결제약정은 그 전 거래일 정산")
            return got
        day = retry_day(res.status_code, body, msg, session, asked)
        if day:
            session = day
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


