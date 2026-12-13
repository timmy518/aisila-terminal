"""중계 웹소켓 프레임."""
import os
import struct

def frame(op, data):
    """보내는 웹소켓 틀 (클라이언트는 가려서 보낸다)"""
    n, key = len(data), os.urandom(4)
    head = bytes([0x80 | op]) + (bytes([0x80 | n]) if n < 126 else bytes([0x80 | 126]) + struct.pack(">H", n) if n < 65536 else bytes([0x80 | 127]) + struct.pack(">Q", n))
    return head + key + bytes(c ^ key[j % 4] for j, c in enumerate(data))


def parse(buf):
    """받은 바이트 앞에서 틀 하나 → (끝 표시, 종류, 내용, 쓴 길이). 아직 다 안 왔으면 None"""
    if len(buf) < 2: return None
    fin, op, masked, n, p = buf[0] & 0x80, buf[0] & 0x0F, buf[1] & 0x80, buf[1] & 0x7F, 2
    if n == 126:
        if len(buf) < 4: return None
        n, p = struct.unpack(">H", buf[2:4])[0], 4
    elif n == 127:
        if len(buf) < 10: return None
        n, p = struct.unpack(">Q", buf[2:10])[0], 10
    key = b""
    if masked:
        if len(buf) < p + 4: return None
        key, p = buf[p:p + 4], p + 4
    if len(buf) < p + n: return None
    data = buf[p:p + n]
    if masked: data = bytes(c ^ key[j % 4] for j, c in enumerate(data))
    return fin, op, data, p + n
