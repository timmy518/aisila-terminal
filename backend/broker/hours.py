"""토스 미국장 시간 판정."""
import time

from broker.us_state import HOURS, SESS

def session_of(ts=None):
    t = ts or time.time()
    return next((name for a, b, name in SESS["windows"] if a <= t < b), None)


def hours_of(ts):
    name = session_of(ts)
    return HOURS[name] if name else None
