"""Finnhub 체결 수신."""
import hashlib
import json
import time

import secret_vault
from streaming.finnhub_filter import FH_CODES, _fh_ok
from streaming.finnhub_symbols import _fh_wanted
from streaming.trades import FH, _emit

def _fh_key():  # 호출 시점에 암호화 볼트에서 복호화 (메모리 평문 캐시 없음)
    return secret_vault.get_secret("finnhub_key")


def _key_tag(key):
    """인증이 거절된 키는 재시도 여부를 비교할 때만 사용한다."""
    return hashlib.sha256(key.encode("utf-8")).digest()


def _fh_run(key):
    from transport.websocket import WebSocket  # 표준 라이브러리만으로 짠 웹소켓 클라이언트
    wait = 5
    while time.time() - FH["seen"] < 300 and _fh_key() == key:
        ws = None
        try:
            ws = WebSocket(f"wss://ws.finnhub.io?token={key}", timeout=30)
            ws.sock.settimeout(3)  # 조용한 시간에도 3초마다 깨어 화면이 새로 보기 시작한 종목을 구독한다
            FH["state"], on, pinged = "받는 중", set(), time.time()
            while time.time() - FH["seen"] < 300 and _fh_key() == key:
                want = _fh_wanted()
                for sym in want - on: ws.send(json.dumps({"type": "subscribe", "symbol": sym.replace("-", ".")}))
                for sym in on - want: ws.send(json.dumps({"type": "unsubscribe", "symbol": sym.replace("-", ".")}))
                on = want
                try: text = ws.recv()
                except TimeoutError:  # 조용한 것일 뿐. 다만 90초 동안 아무것도 안 오면 죽은 연결로 보고 다시 붙는다
                    if time.time() - ws.at > 90: raise ConnectionError("응답 없음")
                    if time.time() - max(ws.at, pinged) > 30: ws.send(b"", 9); pinged = time.time()
                    continue
                if text is None: break
                m = json.loads(text)
                if m.get("type") == "trade":
                    data = m.get("data") or []
                    FH["count"] += len(data)
                    rows = []
                    for d in data:
                        sym, price = str(d.get("s") or "").replace(".", "-"), d.get("p")
                        for code in d.get("c") or []: FH_CODES[str(code)] = FH_CODES.get(str(code), 0) + 1
                        if price and _fh_ok(sym, price): rows.append((sym, price, d.get("t"), d.get("v") or 0, "f"))
                        else: FH["dropped"] = FH.get("dropped", 0) + 1
                    _emit(rows)
                    wait = 5
                elif m.get("type") == "error": FH["state"] = "Finnhub: 시세 수신 오류"
        except ConnectionError as e:
            if "401" in str(e) or "403" in str(e):
                FH["state"], FH["bad"] = "열쇠를 받아 주지 않습니다 — finnhub_key를 확인해 주세요", _key_tag(key)
                break
            FH["state"] = "다시 붙는 중"; time.sleep(wait); wait = min(wait * 2, 120)
        except Exception as e:
            FH["state"] = f"다시 붙는 중 ({type(e).__name__})"; time.sleep(wait); wait = min(wait * 2, 120)
        finally:
            if ws: ws.close()
    if FH["state"] == "받는 중": FH["state"] = "쉬는 중 (보는 화면이 없음)"
    FH["thread"] = None
