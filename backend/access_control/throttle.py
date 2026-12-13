"""로그인 실패 대기 시간."""
import time

from access_control.state import FAILS, LOCK

def blocked(ip):
    now = time.time()
    with LOCK:
        for k in list(FAILS):
            FAILS[k] = [t for t in FAILS[k] if now - t < 600]
            if not FAILS[k]: del FAILS[k]
        mine, everyone = FAILS.get(ip, []), sum(len(v) for v in FAILS.values())
        if len(mine) >= 5 and now - mine[-1] < 300: return int(300 - (now - mine[-1]))
        if everyone >= 30 and now - max(max(v) for v in FAILS.values()) < 300: return 300
    return 0
