"""토스 호출량 집계."""
import threading
import time

from broker.limits import DOC_LIMIT

GROUPS = {}  # 묶음 -> {"lock", "next", "pause", "seen", "calls", "hits429", "streak", "last"}


def group(name):
    g = GROUPS.get(name)
    if g is None:
        g = GROUPS.setdefault(name, {"lock": threading.Lock(), "next": 0.0, "pause": 0.0, "seen": 0, "calls": 0, "hits429": 0, "streak": 0, "last": "", "hist": []})
    return g


def usage(name, span=10.0):
    """그 묶음을 최근 span초 동안 한도의 몇 할 썼나 (0~1+). 아끼기 판단에 쓴다"""
    g, now = group(name), time.time()
    with g["lock"]:
        g["hist"] = [t for t in g["hist"] if now - t < span]
        return len(g["hist"]) / span / limit_of(name)


def limit_of(name):
    """지금 지킬 초당 횟수: 응답 머리로 본 값이 있으면 그것, 없으면 문서 값"""
    g = group(name)
    return g["seen"] or DOC_LIMIT.get(name, 1)
