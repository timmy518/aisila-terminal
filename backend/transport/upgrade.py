"""HTTP upgrade data for WebSocket clients. Keep any bytes following the headers."""
import base64
import os


def request(host, path, extra):
    key = base64.b64encode(os.urandom(16)).decode()
    return (
        f"GET {path} HTTP/1.1\r\nHost: {host}\r\nUpgrade: websocket\r\n"
        f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\n"
        f"Sec-WebSocket-Version: 13\r\n{extra}\r\n\r\n"
    ).encode()


def response_code(line):
    parts = line.split()
    code = parts[1] if len(parts) > 1 else ""
    return code if code.isascii() and code.isdecimal() and len(code) == 3 else "?"


def response(sock, chunk_size=4096):
    """Return a status code, extension flags and the start of the input stream."""
    limit = 65536
    buf = bytearray()
    while True:
        part = sock.recv(chunk_size)
        if not part:
            raise ConnectionError("웹소켓 응답을 받기 전에 연결이 끊겼습니다.")
        start = max(len(buf) - 3, 0)
        buf.extend(part)
        end = buf.find(b"\r\n\r\n", start)
        if end >= 0:
            break
        if len(buf) >= limit:
            raise ConnectionError("웹소켓 응답 머리가 너무 깁니다.")
    if end + 4 > limit:
        raise ConnectionError("웹소켓 응답 머리가 너무 깁니다.")
    lines = buf[:end].decode("latin-1").split("\r\n")
    code = response_code(lines[0]) if lines[0].startswith("HTTP/") else "?"
    extensions = next((line.split(":", 1)[1].lower() for line in lines[1:]
                       if line.lower().startswith("sec-websocket-extensions:")), "")
    return code, extensions, bytes(buf[end + 4:])
