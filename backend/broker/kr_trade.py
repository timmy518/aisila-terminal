"""토스 국내 체결 수량 누적."""
import time

from broker.kr_buffer import KR_EVERY, KR_PEND, KR_SENT
from broker.kr_delivery import _send_kr


def accumulate(sym, price, ms, vol):
    pend, now = KR_PEND.get(sym), time.time()
    total = vol + (pend[2] if pend else 0)
    if now - KR_SENT.get(sym, 0.0) >= KR_EVERY:  # 1초가 지났으면 바로 (쌓인 수량과 함께)
        KR_PEND.pop(sym, None); KR_SENT[sym] = now
        _send_kr([(sym, price, ms, total, "t")])
    else:
        KR_PEND[sym] = [price, ms, total]
    return True
