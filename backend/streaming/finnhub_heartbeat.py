"""Finnhub 연결 유휴 시간 검사."""
import time


def check_idle(ws, pinged):
    if time.time() - ws.at > 90: raise ConnectionError("응답 없음")
    if time.time() - max(ws.at, pinged) > 30: ws.send(b"", 9); pinged = time.time()
    return pinged
