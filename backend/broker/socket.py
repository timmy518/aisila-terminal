"""토스 실시간 통신."""
from transport.upgrade import request, response
import socket
import ssl
from transport.frames import frame, parse
import threading

from broker.channels import WS_HOST, WS_PATH
from broker.diagnosis import hint
from broker.errors import TossError

class WS:
    """토스의 인증 헤더를 사용하고 압축을 요청하지 않는 시세 연결."""

    def __init__(self, tok, timeout=15):
        raw = socket.create_connection((WS_HOST, 443), timeout=timeout)
        self.sock = ssl.create_default_context().wrap_socket(raw, server_hostname=WS_HOST)
        try:
            self.sock.sendall(request(WS_HOST, WS_PATH, "Authorization: Bearer " + tok))
            code, _, self.buf = response(self.sock)
            if code != "101":
                reason = {"403": "ip-not-allowed", "401": "invalid-token"}.get(code, "")
                tip = hint(int(code) if code.isdigit() else 0, reason)
                raise TossError("stream", code, "웹소켓 연결 거절: " + code, tip)
            self.sock.settimeout(2)
        except Exception:
            self.sock.close()
            raise
        self.parts, self.lock = [], threading.Lock()

    def send(self, data, opcode=1):
        if isinstance(data, str): data = data.encode()
        packet = frame(opcode, data)
        with self.lock:
            self.sock.sendall(packet)

    def _frame(self):
        item = parse(self.buf)
        if item is None:
            return None
        fin, op, data, used = item
        self.buf = self.buf[used:]
        return fin, op, data

    def recv(self):
        """다음 글 한 통. 2초 동안 조용하면 None. 끊기면 ConnectionError"""
        while True:
            f = self._frame()
            if f is None:
                try: chunk = self.sock.recv(65536)
                except (socket.timeout, TimeoutError): return None
                if not chunk: raise ConnectionError("연결이 끊김")
                self.buf += chunk
                continue
            fin, op, data = f
            if op == 8: raise ConnectionError("서버가 연결을 닫음")
            if op == 9: self.send(data, 10); continue
            if op == 10: continue
            if op in (1, 2): self.parts = [data]
            elif op == 0: self.parts.append(data)
            if fin: return b"".join(self.parts).decode("utf-8", "replace")

    def close(self):
        try: self.send(b"", 8)
        except OSError: pass
        try: self.sock.close()
        except OSError: pass
