"""토스 실시간 메시지 처리."""
import json
import time

from broker.channels import STREAMS, SUBS
from broker.notices import notice_code
from broker.response import iso_ms
from broker.trade import emit_trade

def on_frame(kind, text, names):
    S = STREAMS[kind]
    S["msgs"] += 1
    try: msg = json.loads(text)
    except ValueError: return
    if not isinstance(msg, dict): return
    typ = msg.get("type")
    if typ == "message":
        d, sym = msg.get("data") or {}, names.get(str(msg.get("topic") or "").rpartition(":")[2])
        try: price, vol = float(d.get("price")), float(d.get("volume") or 0)
        except (TypeError, ValueError): return
        if sym and price > 0 and emit_trade(kind, sym, price, iso_ms(d.get("timestamp")) or int(time.time() * 1000), vol):
            S["trades"] += 1; S["last_trade"] = time.time(); S["state"] = "받는 중"
    elif typ == "subscriptions":
        subs = msg.get("subscribed") or []
        S["subscribed"] = len(subs)
        SUBS[kind] = {str(t).rpartition(":")[2] for t in subs}  # 선언은 통째 바꾸기라 ack 도 지금 구독 전체 (11-06)
        for r in msg.get("rejected") or []:  # 거부된 종목은 고치기 전엔 계속 거부된다(문서) → 다음 선언에서 뺀다
            if isinstance(r, dict): S["rejected"][str(r.get("target") or "").rpartition(":")[2]] = str(r.get("code") or "")
        if len(S["rejected"]) > 500: S["rejected"].clear()
        S["state"] = "받는 중"
    elif typ == "error":
        err = msg.get("error") or {}
        code = notice_code(err.get("code") if isinstance(err, dict) else None)
        S["error"] = time.strftime("%H:%M:%S") + " " + code
        if code == "server-shutdown": raise ConnectionError("토스 서버 배포 — 다시 붙는다")
        S["redeclare"] = True  # 선언 단위 실패는 옛 구독이 그대로 남는다(문서) → stream_loop 이 1초 뒤 다시 선언한다 (11-06, 문서 권장)
