"""토스 요청 간격."""
import time

from broker.limits import SAFETY
from broker.quota import group, limit_of

def pace(name):
    """그 묶음의 차례를 기다린다: 한도의 80% 빠르기로 고르게 (몰아서 부르지 않는다)"""
    g = group(name)
    with g["lock"]:
        now = time.time()
        start = max(now, g["next"], g["pause"])
        g["next"] = start + 1.0 / (limit_of(name) * SAFETY)
    if start > now: time.sleep(start - now)
