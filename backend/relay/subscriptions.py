"""중계 구독 배정."""
import time

from relay.connection import Conn
from relay.limits import IDLE, MAX_SYMS, PER_CONN
from relay.state import LOCK, STATE, WANTED

def want(syms):
    """이 종목들을 받는 연결이 있게 한다 (없으면 100종목까지 남은 연결에 더하거나 새로 연다). 쓰인 시각을 갱신한다"""
    now = time.time()
    with LOCK:
        for s in syms: WANTED[s] = now
        if len(WANTED) > 2000:
            for s in [s for s, at in WANTED.items() if now - at > IDLE]: del WANTED[s]
        STATE["conns"] = [c for c in STATE["conns"] if c.alive]
        mine, total = set(syms), sum(len(c.syms) for c in STATE["conns"])
        have = set()
        for c in STATE["conns"]:
            if mine.intersection(c.syms): c.used = now
            have.update(c.syms)
        for s in syms:
            if s in have or total >= MAX_SYMS: continue
            c = next((c for c in STATE["conns"] if len(c.syms) < PER_CONN), None)
            if c is None:
                if not STATE["conns"]: STATE["started"] = now  # 살아 있는 연결 없이 새로 붙기 시작 (서버를 켠 뒤 처음 · 아무도 안 봐서 모두 닫힌 뒤) — yahoo_down 은 여기서부터 센다
                c = Conn(); STATE["conns"].append(c); c.start()
            c.syms.append(s); c.pending.append(s); c.used = now; have.add(s); total += 1
