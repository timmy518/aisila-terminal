"""Encode one client frame or read one complete frame without consuming a partial one."""
import os
import struct


def _mask(payload, key):
    return bytes(byte ^ key[i % 4] for i, byte in enumerate(payload))


def frame(op, data, *, compressed=False):
    """Build a masked final frame. Compression belongs to the individual connection."""
    n = len(data)
    if n < 126:
        length = bytes([0x80 | n])
    elif n < 65536:
        length = bytes([0x80 | 126]) + struct.pack(">H", n)
    else:
        length = bytes([0x80 | 127]) + struct.pack(">Q", n)
    first = 0x80 | op | (0x40 if compressed else 0)
    key = os.urandom(4)
    return bytes([first]) + length + key + _mask(data, key)


def parse(buf):
    """Return FIN, opcode, payload and bytes consumed, or None until the frame is complete."""
    if len(buf) < 2:
        return None
    size, start = buf[1] & 0x7F, 2
    if size == 126:
        if len(buf) < 4:
            return None
        size, start = struct.unpack(">H", buf[2:4])[0], 4
    elif size == 127:
        if len(buf) < 10:
            return None
        size, start = struct.unpack(">Q", buf[2:10])[0], 10
    masked = buf[1] & 0x80
    if masked:
        start += 4
    end = start + size
    if len(buf) < end:
        return None
    payload = buf[start:end]
    if masked:
        payload = _mask(payload, buf[start - 4:start])
    return buf[0] & 0x80, buf[0] & 0x0F, payload, end
