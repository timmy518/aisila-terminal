"""관제·시세 공통 웹소켓."""
import base64
import os
import socket
import ssl
from transport.frames import frame, parse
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

    def send(self, data, opcode=1):
        if isinstance(data, str):
            data = data.encode()
        compressed = self.deflate and opcode == 1
        if compressed:
            packer = zlib.compressobj(wbits=-15)
            data = (packer.compress(data) + packer.flush(zlib.Z_SYNC_FLUSH))[:-4]
        self.sock.sendall(frame(opcode, data, compressed=compressed))

    def recv(self):
        """Keep partial frames in the buffer on timeout. Return None on a close frame."""
        while True:
            item = parse(self.buf)
            if item is None:
                self._more()
                continue
            fin, op, data, used = item
            packed = bool(self.buf[0] & 0x40)
            self.buf = self.buf[used:]
            if op == 8: return None
            if op == 9: self.send(data, 10); continue
            if op == 10: continue
            if op in (1, 2): self.parts, self.packed = [data], packed
            else: self.parts.append(data)
            if fin:
                data, packed = b"".join(self.parts), self.packed
                if packed:
                    if self.fresh: self.inflater = zlib.decompressobj(-15)
                    data = self.inflater.decompress(data + b"\x00\x00\xff\xff")
                return data.decode("utf-8", "replace")

    def close(self):
        try: self.sock.close()
        except Exception: pass
