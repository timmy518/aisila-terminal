"""Yahoo 중계 연결."""
from relay.pricing import take_price
from relay.messages import consume
from relay.upgrade import upgrade
import json
import socket
import ssl
import threading
import time

from relay.frames import frame
from relay.limits import IDLE
from relay.state import LOCK, STATE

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
        buf = upgrade(sock, HOST, PATH)
        with LOCK: first, self.pending = list(self.syms), []
        sock.sendall(frame(1, json.dumps({"subscribe": first}).encode()))
        self.state = "열림"; STATE["open_at"] = time.time()
        sock.settimeout(2)
        # 첫 메시지가 연결 응답과 함께 왔다면 다음 수신 전에 처리한다.
        buf, parts = consume(sock, buf, [], self.take)
        while self.alive:
            if time.time() - self.used > IDLE: self.alive = False; break  # 이 연결의 종목을 1분 동안 아무도 안 불렀다
            with LOCK: more, self.pending = self.pending, []
            if more: sock.sendall(frame(1, json.dumps({"subscribe": more}).encode()))
            STATE["open_at"] = time.time()
            try: chunk = sock.recv(65536)
            except socket.timeout: continue
            if not chunk: raise ConnectionError("Yahoo가 연결을 닫음")
            buf += chunk
            buf, parts = consume(sock, buf, parts, self.take)
        try: sock.sendall(frame(8, b""))
        except OSError: pass

    def take(self, text):
        take_price(text)
