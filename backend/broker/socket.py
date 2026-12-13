"""토스 실시간 통신."""
import base64
import os
import socket
import ssl
import struct
import threading

from broker.channels import WS_HOST, WS_PATH
from broker.diagnosis import hint
from broker.errors import TossError
from broker.notices import response_code

class WS:
    """토스 웹소켓 (표준 라이브러리만 — 연결할 때 Authorization 머리를 붙여야 해서 atlas.WebSocket 을 못 쓴다). 압축은 청하지 않는다"""

    def __init__(self, tok, timeout=15):
        raw = socket.create_connection((WS_HOST, 443), timeout=timeout)
        self.sock = ssl.create_default_context().wrap_socket(raw, server_hostname=WS_HOST)
        key = base64.b64encode(os.urandom(16)).decode()
        head = ("GET " + WS_PATH + " HTTP/1.1\r\nHost: " + WS_HOST + "\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: " + key
                + "\r\nSec-WebSocket-Version: 13\r\nAuthorization: Bearer " + tok + "\r\n\r\n")
        self.sock.sendall(head.encode())
        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = self.sock.recv(4096)
            if not chunk: raise ConnectionError("연결하다 끊김")
            buf += chunk
            if len(buf) > 65536: raise ConnectionError("연결 응답이 너무 김")
        top, _, self.buf = buf.partition(b"\r\n\r\n")
        line = top.split(b"\r\n", 1)[0].decode("latin-1")
        if " 101" not in line:
            self.sock.close()
            code = response_code(line)
            raise TossError("stream", code, "웹소켓 연결 거절: " + code, hint(int(code) if code.isdigit() else 0, "ip-not-allowed" if code == "403" else "invalid-token" if code == "401" else ""))
        self.sock.settimeout(2)
        self.parts, self.lock = [], threading.Lock()

    def send(self, data, opcode=1):
        if isinstance(data, str): data = data.encode()
        n, mask = len(data), os.urandom(4)
        size = bytes([0x80 | n]) if n < 126 else bytes([0x80 | 126]) + struct.pack(">H", n) if n < 65536 else bytes([0x80 | 127]) + struct.pack(">Q", n)
        with self.lock: self.sock.sendall(bytes([0x80 | opcode]) + size + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))

    def _frame(self):
        b = self.buf
        if len(b) < 2: return None
        n, i = b[1] & 0x7F, 2
        if n == 126:
            if len(b) < 4: return None
            n, i = struct.unpack(">H", b[2:4])[0], 4
        elif n == 127:
            if len(b) < 10: return None
            n, i = struct.unpack(">Q", b[2:10])[0], 10
        mask = None
        if b[1] & 0x80:
            if len(b) < i + 4: return None
            mask, i = b[i:i + 4], i + 4
        if len(b) < i + n: return None
        data, self.buf = b[i:i + n], b[i + n:]
        if mask: data = bytes(x ^ mask[k % 4] for k, x in enumerate(data))
        return b[0] & 0x80, b[0] & 0x0F, data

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
