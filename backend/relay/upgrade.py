"""Yahoo 시세 연결의 식별 헤더와 초기 메시지."""
from transport.upgrade import request, response


def upgrade(sock, host, path):
    sock.sendall(request(host, path, "User-Agent: Mozilla/5.0 (AISiLa Terminal)"))
    code, _, remainder = response(sock)
    if code != "101":
        raise ConnectionError("웹소켓 연결 거절: HTTP " + code)
    return remainder
