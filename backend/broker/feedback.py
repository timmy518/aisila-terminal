"""토스 한도 응답 처리."""
import random
import time

from broker.quota import group

def learn(name, res):
    """응답 머리에서 한도를 배우고, 남은 몫이 바닥이면 쉬고, 429면 묶음을 멈춘다"""
    g, h = group(name), res.headers
    try:
        lim = float(h.get("X-RateLimit-Limit") or 0)
        if lim > 0: g["seen"] = lim
    except ValueError: pass
    with g["lock"]:
        now = time.time()
        if res.status_code == 429:
            g["hits429"] += 1; g["streak"] += 1
            try: wait = float(h.get("Retry-After") or 0)
            except ValueError: wait = 0
            if wait <= 0: wait = min(30, 2 ** (g["streak"] - 1))
            g["pause"] = max(g["pause"], now + wait + random.uniform(0, 0.3))
            g["last"] = f"{time.strftime('%H:%M:%S')} 429 → {wait:.1f}초 멈춤"
            return
        g["streak"] = 0
        try:
            left, reset = float(h.get("X-RateLimit-Remaining") or 99), float(h.get("X-RateLimit-Reset") or 0)
            if left <= 1 and reset > 0: g["pause"] = max(g["pause"], now + reset)
        except ValueError: pass
