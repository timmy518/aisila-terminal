"""국내 관측소별 조위 상태 산출."""
from datetime import datetime

import tsunami_gate
from coastal.duration import trailing_minutes
from coastal.failures import problem
from coastal.korea.clock import KST
from coastal.korea.recent import series
from coastal.korea.stations import SHOW_ONLY
from coastal.policy import FACTOR, RUN_MIN
from coastal.residuals import residual
from coastal.smoothing import med3


def station(code, name, lon, lat, base):
    r = {"code": code, "name": name, "lon": lon, "lat": lat, "tide": None, "res": None, "lim": None, "run": 0, "state": "nodata", "ts": None, "error": "", "basis": "", "wx": ""}
    try:
        s = series(code)
        if s:
            y = med3([v for _, v in s]); r["tide"] = s[-1][1]
            r["ts"] = int(datetime.strptime(s[-1][0], "%Y-%m-%d %H:%M").replace(tzinfo=KST).timestamp())
            res = residual(y)
            if res:
                r["res"] = round(res[-1], 1); r["peak"] = round(max(res, key=abs), 1)
                p = base.get(code)
                if p:
                    lim = round(p * FACTOR, 1); r["lim"] = lim
                    run = r["run"] = trailing_minutes(res, lim)
                    r["state"] = "show" if code in SHOW_ONLY else "over" if run >= RUN_MIN else "high" if abs(res[-1]) > p else "normal"
                    if r["state"] == "over":  # 2026-11-02: 근거(지진·공식 쓰나미 정보)가 없으면 '조위 이상'으로만 — 풍랑·부진동으로도 이만큼 커진다
                        r["basis"] = tsunami_gate.basis(lat, lon)
                        if not r["basis"]: r["state"] = "anom"
                else: r["state"] = "show" if code in SHOW_ONLY else "nobase"
    except Exception as e:
        r["error"] = problem(e)
    try: r["wx"] = tsunami_gate.weather(lat, lon)  # 풍랑·강풍 특보 (표시만)
    except Exception: pass
    return r
