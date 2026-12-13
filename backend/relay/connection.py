"""Yahoo 중계 연결."""
import base64
import json
import os
import socket
import ssl
import struct
import threading
import time

from relay.frames import frame, parse
from relay.limits import IDLE
from relay.protobuf import decode
from relay.state import LAST, LOCK, NEWS, STATE

HOST, PATH = "streamer.finance.yahoo.com", "/?version=2"


class Conn(threading.Thread):
    """Yahoo 스트림 연결 하나 (100종목까지). 끊기면 5초 뒤 다시, 1분 동안 안 쓰이면 스스로 닫는다"""

    def __init__(self):
        super().__init__(daemon=True)
        self.syms, self.pending, self.used, self.alive, self.state, self.sock = [], [], time.time(), True, "연결 중", None

    def run(self):
        while self.alive:
            try: self.session()
            except Exception as e:
                with LOCK: STATE["errors"] += 1; STATE["error"] = f"{time.strftime('%H:%M:%S')} {type(e).__name__}: {str(e)[:100]}"
                self.state = "끊김"
            finally:
                try:
                    if self.sock: self.sock.close()
                except OSError: pass
                self.sock = None
            if self.alive: time.sleep(5)
        self.state = "닫힘"

    def session(self):
        raw = socket.create_connection((HOST, 443), timeout=15)
        self.sock = sock = ssl.create_default_context().wrap_socket(raw, server_hostname=HOST)
        key = base64.b64encode(os.urandom(16)).decode()
        sock.sendall((f"GET {PATH} HTTP/1.1\r\nHost: {HOST}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {key}\r\n"
                      "Sec-WebSocket-Version: 13\r\nUser-Agent: Mozilla/5.0 (AISiLa Terminal)\r\n\r\n").encode())
        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = sock.recv(4096)
            if not chunk: raise ConnectionError("응답 없이 닫힘")
            buf += chunk
            if len(buf) > 65536: raise ConnectionError("응답 머리가 너무 김")
        head, buf = buf.split(b"\r\n\r\n", 1)
        if b" 101" not in head.split(b"\r\n", 1)[0]: raise ConnectionError(head.split(b"\r\n", 1)[0].decode("latin-1")[:60])
        with LOCK: first, self.pending = list(self.syms), []
        sock.sendall(frame(1, json.dumps({"subscribe": first}).encode()))
        self.state = "열림"; STATE["open_at"] = time.time()
        sock.settimeout(2)
        parts = []
        while self.alive:
            if time.time() - self.used > IDLE: self.alive = False; break  # 이 연결의 종목을 1분 동안 아무도 안 불렀다
            with LOCK: more, self.pending = self.pending, []
            if more: sock.sendall(frame(1, json.dumps({"subscribe": more}).encode()))
            STATE["open_at"] = time.time()
            try: chunk = sock.recv(65536)
            except socket.timeout: continue
            if not chunk: raise ConnectionError("Yahoo가 연결을 닫음")
            buf += chunk
            while True:
                got = parse(buf)
                if not got: break
                fin, op, data, used = got
                buf = buf[used:]
                if op == 9: sock.sendall(frame(10, data)); continue  # 핑 → 퐁
                if op == 8: raise ConnectionError("Yahoo가 닫음 틀을 보냄")
                if op in (0, 1, 2): parts.append(data)
                if fin and parts:
                    text, parts = b"".join(parts), []
                    self.take(text)
        try: sock.sendall(frame(8, b""))
        except OSError: pass

    def take(self, text):
        try:
            msg = json.loads(text)
            if msg.get("type") != "pricing": return
            t = decode(msg["message"])
        except (ValueError, KeyError, IndexError, struct.error): return
        if not t.get("sym") or not (t.get("price") or 0) > 0: return
        with LOCK:
            STATE["seq"] += 1; STATE["msgs"] += 1
            LAST[t["sym"]] = [STATE["seq"], round(t["price"], 6), t.get("hours"), t.get("time")]
        with NEWS: NEWS.notify_all()
