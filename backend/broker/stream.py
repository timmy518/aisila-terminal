"""토스 연결 수명과 재시도."""
import json
import random
import time

from broker.channels import CHANNEL, DECL, STREAMS, SUBS, WS_IDLE, WS_PING
from broker.config import conf
from broker.errors import TossError, stamp
from broker.events import on_frame
from broker.kr_buffer import kr_flush
from broker.kr_order import kr_wanted
from broker.socket import WS
from broker.state import TOKEN, TOKEN_LOCK
from broker.subscriptions import us_wanted
from broker.tokens import token

def stream_loop(stop, kind="kr"):
    S, wanted, idle_note = STREAMS[kind], (kr_wanted if kind == "kr" else us_wanted), ("쉬는 중 (보는 국내 종목이 없거나 장 밖)" if kind == "kr" else "쉬는 중 (데이마켓 밖이고 Yahoo가 받는 중)")
    ws, declared, back, ping_at, decl_at, used_at, names = None, None, 1.0, 0.0, 0.0, 0.0, {}
    want, want_at, flush_at, ws_tok = {}, 0.0, 0.0, ""
    try:
        while not stop.is_set():
            try:
                now = time.time()
                if ws is None or now - want_at >= 1.0:  # 받을 종목은 1초에 한 번만 다시 센다 (11-06 — 글마다 세면 지도 100종목일 때 CPU 를 먹었다. 선언도 어차피 1초에 한 번)
                    want, want_at = (wanted() if conf("toss_client_id") and conf("toss_client_secret") else {}), now
                if want: used_at = now
                if not want and (ws is None or now - used_at > WS_IDLE):  # 볼 종목이 1분 동안 없으면 닫는다 (연결 자리를 비워 둔다)
                    if ws is not None: ws.close(); ws, declared = None, None
                    S.update(state=idle_note, codes=0, subscribed=0); SUBS[kind] = set(); DECL[kind] = set()
                    stop.wait(2); continue
                if ws is None:
                    S["state"] = "연결 중"; SUBS[kind] = set(); DECL[kind] = set()
                    ws_tok = token()
                    ws = WS(ws_tok); S["connects"] += 1; declared, ping_at = None, now
                codes = sorted(want)
                if (codes != declared or S.get("redeclare")) and now - decl_at >= 1.0:  # 선언은 초당 5회까지 — 1초에 한 번만 (선언이 실패했으면 다시)
                    ws.send(json.dumps([{"type": CHANNEL[kind], "codes": codes}]) if codes else "[]")
                    declared, decl_at, names = codes, now, dict(want)
                    S["codes"], S["redeclare"], DECL[kind] = len(codes), False, set(codes)
                    if not codes: S["subscribed"] = 0; SUBS[kind] = set()
                if now - ping_at >= WS_PING: ws.send("PING"); ping_at = now  # 서버는 우리 쪽에서 180초 동안 아무것도 안 오면 끊는다
                text = ws.recv()
                back = 1.0
                if text is not None: on_frame(kind, text, names)
                if kind == "kr" and time.time() - flush_at >= 0.2: kr_flush(); flush_at = time.time()  # 묶어 둔 국내 체결 중 1초 지난 것 (10-28) — 0.2초마다만 (11-06)
            except Exception as e:
                if ws is not None: ws.close()
                ws, declared, want_at = None, None, 0.0
                S["error"], S["state"] = stamp(e), "다시 붙는 중"; SUBS[kind] = set(); DECL[kind] = set()
                wait = back
                if isinstance(e, TossError) and e.code == "401":
                    with TOKEN_LOCK:  # 토큰이 죽었다 → 다음에 새로 (이 연결이 쓴 토큰일 때만 — 다른 스레드가 이미 새로 받았으면 그대로, 11-06)
                        if TOKEN["value"] == ws_tok: TOKEN.update(value="", until=0.0)
                if isinstance(e, TossError) and e.code == "403": wait = 300  # 허용 IP 문제 — 사람이 고칠 때까지 5분마다만
                stop.wait(wait + random.uniform(0, 0.5))
                back = min(back * 2, 60)
    finally:
        SUBS[kind] = set()
        DECL[kind] = set()
        S.update(state="종료", codes=0, subscribed=0)
        if ws is not None:
            ws.close()
