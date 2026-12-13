"""국제 관측소별 조위 상태 산출."""
import time

import tsunami_gate
from coastal.duration import trailing_minutes
from coastal.failures import problem
from coastal.ioc.residuals import residual
from coastal.ioc.rules import LATE_S
from coastal.ioc.series import series
from coastal.policy import FACTOR, RUN_MIN


def station(st, base):
    r = {k: st[k] for k in ("code", "name", "en", "country", "lon", "lat")}
    r.update(tide=None, res=None, peak=None, lim=None, run=0, state="nodata", ts=None, error="", basis="", wx="")
    try:
        g, ts = series(st, 135)
        if ts:
            r["ts"] = ts; r["tide"] = next((round(v, 1) for v in reversed(g) if v is not None), None)
            res = residual(g)
            if time.time() - ts > LATE_S: r["state"] = "late"
            elif res:
                r["res"] = round(res[-1], 1); r["peak"] = round(max(res, key=abs), 1)
                p = base.get(st["code"])
                if p:
                    lim = round(p * FACTOR, 1); r["lim"] = lim
                    run = r["run"] = trailing_minutes(res, lim)
                    r["state"] = "over" if run >= RUN_MIN else "high" if abs(res[-1]) > p else "normal"
                    if r["state"] == "over":  # 2026-11-02: 근거(지진·공식 쓰나미 정보)가 없으면 '조위 이상'으로만
                        r["basis"] = tsunami_gate.basis(r["lat"], r["lon"])
                        if not r["basis"]: r["state"] = "anom"
                else: r["state"] = "nobase"
            else: r["state"] = "gap"
    except Exception as e:
        r["error"] = problem(e)
    try: r["wx"] = tsunami_gate.weather(r["lat"], r["lon"])  # 풍랑·강풍 특보 (표시만)
    except Exception: pass
    return r
