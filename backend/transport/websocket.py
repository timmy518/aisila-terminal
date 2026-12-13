"""관제·시세 공통 웹소켓."""
import base64
import os
import socket
import ssl
import struct
import time
import zlib
from urllib.parse import urlparse

# ================================================================ 선박
class WebSocket:
    """표준 라이브러리만으로 쓰는 웹소켓 클라이언트 (받기 위주). 압축(permessage-deflate)을 받아들인다."""

    def __init__(self, url, timeout=60):
        u = urlparse(url)
        raw = socket.create_connection((u.hostname, u.port or 443), timeout=timeout)
        self.sock = ssl.create_default_context().wrap_socket(raw, server_hostname=u.hostname)
        key = base64.b64encode(os.urandom(16)).decode()
        self.sock.sendall((f"GET {(u.path or '/') + ('?' + u.query if u.query else '')} HTTP/1.1\r\nHost: {u.hostname}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {key}\r\n"
                           "Sec-WebSocket-Version: 13\r\nSec-WebSocket-Extensions: permessage-deflate; client_no_context_takeover\r\n\r\n").encode())
        self.buf, self.parts, self.packed, self.at = b"", [], False, time.time()  # at: 상대에게서 마지막으로 무언가 받은 때
        while b"\r\n\r\n" not in self.buf: self._more()
        head, _, self.buf = self.buf.partition(b"\r\n\r\n")
        lines = head.decode("latin-1").split("\r\n")
        if " 101" not in lines[0]: raise ConnectionError(lines[0])
        ext = next((line.split(":", 1)[1].lower() for line in lines[1:] if line.lower().startswith("sec-websocket-extensions:")), "")
        self.deflate, self.fresh, self.inflater = "permessage-deflate" in ext, "server_no_context_takeover" in ext, zlib.decompressobj(-15)

    def _more(self):
        chunk = self.sock.recv(65536)
        if not chunk: raise ConnectionError("연결이 끊김")
        self.buf += chunk
        self.at = time.time()

    def _take(self, n):
        while len(self.buf) < n: self._more()
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def send(self, data, opcode=1):
        if isinstance(data, str): data = data.encode()
        first = 0x80 | opcode
        if self.deflate and opcode == 1:
            packer = zlib.compressobj(wbits=-15)
            data, first = (packer.compress(data) + packer.flush(zlib.Z_SYNC_FLUSH))[:-4], first | 0x40
        n, mask = len(data), os.urandom(4)
        size = bytes([0x80 | n]) if n < 126 else bytes([0x80 | 126]) + struct.pack(">H", n) if n < 65536 else bytes([0x80 | 127]) + struct.pack(">Q", n)
        self.sock.sendall(bytes([first]) + size + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))

    def recv(self):
        """다음 글 한 통. 상대가 닫으면 None. 소켓에 짧은 제한 시간을 걸어 두었으면 조용할 때 TimeoutError가 나는데, 받던 조각은 되돌려 놓으므로 다시 부르면 이어서 받는다."""
        while True:
            used = []
            def take(n):
                used.append(self._take(n))
                return used[-1]
            try:
                b0, b1 = take(2)
                op, n = b0 & 0x0F, b1 & 0x7F
                if n == 126: n = struct.unpack(">H", take(2))[0]
                elif n == 127: n = struct.unpack(">Q", take(8))[0]
                mask = take(4) if b1 & 0x80 else None
                data = take(n)
            except TimeoutError:
                self.buf = b"".join(used) + self.buf
                raise
            if mask: data = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
            if op == 8: return None
            if op == 9: self.send(data, 10); continue
            if op == 10: continue
            if op in (1, 2): self.parts, self.packed = [data], bool(b0 & 0x40)
            else: self.parts.append(data)
            if b0 & 0x80:
                data, packed = b"".join(self.parts), self.packed
                if packed:
                    if self.fresh: self.inflater = zlib.decompressobj(-15)
                    data = self.inflater.decompress(data + b"\x00\x00\xff\xff")
                return data.decode("utf-8", "replace")

    def close(self):
        try: self.sock.close()
        except Exception: pass
