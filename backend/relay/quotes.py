"""중계 시세 API."""
import re
import threading
import time

from fastapi import APIRouter, HTTPException, Query

from relay.availability import yahoo_down
from relay.fallback import google_loop
from relay.state import EXTRA, GOOGLE, LAST, LOCK, NEWS, STATE
from relay.subscriptions import want
from relay.supplement import toss_covering

router = APIRouter()

RE_SYM = re.compile(r"^[A-Z0-9^=.\-]{1,15}$")


@router.get("/yrelay")
def yrelay(after: int = 0, syms: str = "", group: str = Query("", alias="set"), wait: float = 0):
    names = [s for s in syms.upper().split(",") if s][:300]
    if group == "map":
        try:
            from markets.heatmap import MAP
            names += [r["sym"] for r in (MAP.data or MAP.get() or [])]  # 다시 켠 직후 아직 아무도 지도를 안 불렀으면 여기서 받아 둔다 (10-27)
        except Exception: pass
    names = [s for s in dict.fromkeys(names) if RE_SYM.match(s)]
    if not names: raise HTTPException(status_code=400, detail="종목이 없습니다")
    want(names)
    # 게시용에서 웹 자동 수집 중지
    # if yahoo_down() and GOOGLE["thread"] is None and not toss_covering():  # 구글 예비 경로 (Yahoo가 막혀 있고 토스도 대신 받지 않을 때만)
    #     GOOGLE["thread"] = threading.Thread(target=google_loop, daemon=True); GOOGLE["thread"].start()
    def pick(since):
        with LOCK:
            if since > STATE["seq"]: since = 0  # 서버가 다시 켜져 번호가 처음부터
            return [[s, v[1], v[2], v[3]] for s, v in LAST.items() if v[0] > since], STATE["seq"], sum(1 for c in STATE["conns"] if c.alive and c.state == "열림")

    rows, seq, opened = pick(after)
    if not rows and wait > 0:  # 새 값이 없으면 들어올 때까지(최대 wait초) 기다린다
        with NEWS: NEWS.wait(timeout=min(wait, 3.0))
        rows, seq, opened = pick(after)
    toss = max(("toss-day", "toss-fb"), key=lambda k: EXTRA.get(k, [0.0, 0])[0])  # 토스가 10초 안에 값을 넣었으면 그 갈래
    toss_on = time.time() - EXTRA.get(toss, [0.0, 0])[0] < 10
    return {"seq": seq, "rows": rows, "open": opened, "src": "google" if GOOGLE["thread"] is not None else toss if toss_on else "yahoo"}
