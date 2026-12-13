"""야후 중계 연결 응답 해석."""
import base64
import os


def upgrade(sock, host, path):
    key = base64.b64encode(os.urandom(16)).decode()
    sock.sendall((f"GET {path} HTTP/1.1\r\nHost: {host}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {key}\r\n"
                  "Sec-WebSocket-Version: 13\r\nUser-Agent: Mozilla/5.0 (AISiLa Terminal)\r\n\r\n").encode())
    buf = b""
    while b"\r\n\r\n" not in buf:
        chunk = sock.recv(4096)
        if not chunk: raise ConnectionError("응답 없이 닫힘")
        buf += chunk
        if len(buf) > 65536: raise ConnectionError("응답 머리가 너무 김")
    head, buf = buf.split(b"\r\n\r\n", 1)
    if b" 101" not in head.split(b"\r\n", 1)[0]: raise ConnectionError(head.split(b"\r\n", 1)[0].decode("latin-1")[:60])
    return buf
