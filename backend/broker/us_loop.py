"""토스 미국 시세 보완 작업."""
import sys
import time

from broker.calendar import sessions
from broker.channels import STREAMS, US_WANT, WS_MAX
from broker.config import conf
from broker.errors import stamp
from broker.hours import session_of
from broker.quota import usage
from broker.us_idle import us_idle
from broker.us_order import us_priority
from broker.us_prices import us_rest
from broker.us_state import RE_US, SESSION_KO, US, US_REST_EVERY

def us_loop(stop):
    while not stop.is_set():
        t0 = time.time()
        try:
            yr = sys.modules.get("yahoo_relay")
            if yr is None or not hasattr(yr, "inject"): us_idle("쉬는 중"); stop.wait(5); continue
            if not (conf("toss_client_id") and conf("toss_client_secret")): us_idle("쉬는 중 (열쇠 없음)"); stop.wait(5); continue
            with yr.LOCK: syms = [s for s, at in yr.WANTED.items() if t0 - at < 60 and RE_US.match(s)]
            if not syms: us_idle("쉬는 중 (보는 화면 없음)"); stop.wait(2); continue
            sessions()
            sess = session_of()
            if sess == "dayMarket": mode, src = "데이마켓 — Yahoo·구글에 값이 없어 토스로", "toss-day"
            elif sess and yr.yahoo_down():
                if usage("MARKET_DATA") > 0.5: us_idle("Yahoo 끊김 — 토스 현재가 한도를 절반 넘게 쓰는 중이라 구글 예비에 맡김"); stop.wait(5); continue
                mode, src = f"{SESSION_KO[sess]} — Yahoo가 끊겨 구글보다 먼저 토스로", "toss-fb"
            else:
                us_idle(f"쉬는 중 ({SESSION_KO[sess]} — Yahoo가 받는 중이라 토스는 아낌)" if sess else "쉬는 중 (미국 장 밖)"); stop.wait(5); continue
            ordered = us_priority(syms)
            US_WANT.update(codes={s.replace("-", "."): s for s in ordered[:WS_MAX]}, at=t0)
            US.update(mode=mode, src=src, ws_syms=min(len(ordered), WS_MAX))
            S = STREAMS["us"]
            live = S["state"] == "받는 중" and S["subscribed"] > 0
            rest = ordered[WS_MAX:] if live else ordered  # 웹소켓이 받는 동안엔 나머지만 조회
            gap = US_REST_EVERY * (2 if usage("MARKET_DATA") > 0.5 else 1)
            if rest and t0 - US["rest_at"] >= gap:
                US["rest_at"] = t0
                rows = us_rest(rest)
                if rows: yr.inject(rows, src)
                US["polls"] += 1; US["rows"] += len(rows)
            elif not rest: US["rest_syms"] = 0
        except Exception as e:
            US["error"] = stamp(e); stop.wait(10)
        stop.wait(max(0.2, 1.0 - (time.time() - t0)))
