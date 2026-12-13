"""Yahoo 시세 메시지 해석."""
import base64
import struct

def decode(b64):
    """Yahoo 스트림 메시지(base64로 싼 protobuf)에서 필요한 칸만: 1 종목 · 2 가격(float32) · 3 시각(지그재그 → ms) · 7 장 구분(proto3라 0=장 전이면 칸이 없다)"""
    b, i, out = base64.b64decode(b64), 0, {}

    def varint():
        nonlocal i
        v = shift = 0
        while True:
            c = b[i]; i += 1
            v |= (c & 0x7F) << shift; shift += 7
            if not c & 0x80: return v

    while i < len(b):
        tag = varint(); field, kind = tag >> 3, tag & 7
        if kind == 0:
            v = varint()
            if field == 7: out["hours"] = v
            elif field == 3: out["time"] = v // 2
        elif kind == 1: i += 8
        elif kind == 2:
            n = varint()
            if field == 1: out["sym"] = b[i:i + n].decode("utf-8", "replace")
            i += n
        elif kind == 5:
            if field == 2: out["price"] = struct.unpack_from("<f", b, i)[0]
            i += 4
        else: break
    return out
