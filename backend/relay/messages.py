"""야후 중계 메시지 조립."""
from relay.frames import frame, parse


def consume(sock, buf, parts, take):
    while True:
        got = parse(buf)
        if not got: break
        fin, op, data, used = got
        buf = buf[used:]
        if op == 9: sock.sendall(frame(10, data)); continue  # 핑 → 퐁
        if op == 8: raise ConnectionError("Yahoo가 닫음 틀을 보냄")
        if op in (0, 1, 2): parts.append(data)
        if fin and parts:
            text, parts = b"".join(parts), []
            take(text)
    return buf, parts
