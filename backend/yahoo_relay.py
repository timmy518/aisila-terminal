"""Yahoo 실시간 시세(스트림) 대신 받기 — 2026-10-27.

화면(terminal.html)은 시세를 브라우저가 wss://streamer.finance.yahoo.com 에 직접 붙어 받는다. 그런데 사용자 크롬은 그 연결이 열리기 전에 실패한다
(같은 PC의 다른 프로그램·다른 브라우저는 된다 — 크롬의 확장이나 Yahoo 쿠키 때문으로 봄, 미확인). 그런 브라우저만 이 주소를 1초마다 부르고,
NAS가 대신 Yahoo 스트림에 붙어 받은 값을 넘긴다. 직접 되는 브라우저는 이것을 쓰지 않는다. (사용자 승인: "그렇게 시도해봐")
  GET /api/mkt/yrelay?after=SEQ&syms=A,B,…[&set=map]
      → {"seq": n, "rows": [[종목, 가격, 장 구분(1 정규장 · 그 밖은 시간외/없음), 시각 ms], …], "open": 열린 연결 수}
      after 뒤에 값이 바뀐 종목의 마지막 값만 준다. set=map이면 시장 지도의 종목(503)을 더한다.
      wait=초(3까지): 새 값이 없으면 그만큼 기다렸다가 답한다 — 화면이 쉬지 않고 이어 받게 (10-27 사용자 "그렇게 진행하고": 1초마다 가져오던 것을 바꿈)
  GET /api/mkt/yrelay/status → 연결별 상태·받은 메시지 수·마지막 오류
  - Yahoo는 한 연결에 앞의 100종목만 보낸다(10-27 실측) → 100종목씩 나눠 연결한다.
  - 그 연결의 종목을 1분 동안 아무 화면도 안 부르면 그 연결을 닫는다 (상시로 붙어 있지 않는다).
  - 표준 라이브러리만 쓴다(웹소켓을 손으로 — 컨테이너에 꾸러미를 더 깔지 않으려고).
  - 구글 예비 경로 (10-27 사용자 "그럼 예비경로로만 해둬"): NAS가 Yahoo에 20초 넘게 하나도 못 붙으면 그때만, 부르는 미국 종목을 구글 파이낸스 일괄 조회로 5초마다 물어
    같은 자리에 넣는다(답의 src가 'google'). Yahoo가 다시 열리면 멈춘다. 구글은 종목마다 거래소가 필요해서 나스닥·뉴욕 두 후보를 같이 보내 맞는 쪽을 data/google_exchange.json에 기억한다.
  - 토스 (10-27 사용자 "그렇게 해서 진행해" · "로직상 아낄수있는부분은 아낄수있게"): toss.py 가 inject() 로 같은 자리에 넣는다. toss.py 는 WANTED(화면이 부른 종목)를 보고 정한다.
    데이마켓(한국 낮 — Yahoo·구글에 값이 없음)에는 늘(답의 src 'toss-day', 장 구분 4), 프리·정규·애프터에는 Yahoo가 끊겼을 때만(src 'toss-fb').
    토스가 대신 받는 동안엔 구글 예비를 돌리지 않는다(겹쳐 부르지 않게). 토스가 못 하면(열쇠 없음·한도 여유 없음) 구글이 그대로 맡는다."""
import re
import threading
import time

from fastapi import APIRouter, HTTPException, Query
from relay.state import EXTRA, GOOGLE, LAST, LOCK, NEWS, STATE, WANTED
from relay.supplement import inject, toss_covering
from relay.availability import yahoo_down
from relay.subscriptions import want
from relay.fallback import google_loop

router = APIRouter(prefix="/api/mkt")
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


@router.get("/yrelay/status")
def yrelay_status():
    with LOCK:
        conns = [{"syms": len(c.syms), "state": c.state, "idle_s": round(time.time() - c.used)} for c in STATE["conns"] if c.alive]
        return {"conns": conns, "msgs": STATE["msgs"], "errors": STATE["errors"], "error": STATE["error"], "symbols_seen": len(LAST),
                "google": {"on": GOOGLE["thread"] is not None, "polls": GOOGLE["polls"], "rows": GOOGLE["rows"], "error": GOOGLE["error"], "exchanges": len(GOOGLE["exch"] or {})},
                "extra": {name: {"last_sec": round(time.time() - v[0]), "rows": v[1]} for name, v in EXTRA.items()}}
