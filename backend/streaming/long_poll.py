"""체결 응답 대기와 재개 위치."""
import time

from streaming.trades import FH, FH_COND


def wait_for_trades(after, now):
    """FH_COND 잠금을 잡은 호출자에서 실행한다."""
    if after <= 0 or after > FH["seq"] or FH["seq"] - after > 2000: after = FH["seq"]  # 처음이거나, 서버가 다시 켜졌거나, 너무 밀렸으면 지금부터
    end = now + (20 if FH["waiting"] < 12 else 1)  # 기다리는 화면이 너무 많으면 오래 붙잡지 않는다 (요청을 처리할 일꾼이 모자라지 않게)
    FH["waiting"] += 1
    try:
        while FH["seq"] <= after and time.time() < end: FH_COND.wait(timeout=max(0.05, end - time.time()))
    finally: FH["waiting"] -= 1
    fresh = FH["seq"] > after
    return after, fresh
