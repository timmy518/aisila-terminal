"""토스 국내 체결 대기열."""
import time

from broker.kr_delivery import _send_kr

# 국내 체결 묶기 (10-28 — 시장 탭 국내 테이프 40종목을 붙이면서): 대형주는 매수·매도 호가 사이를 오가며 초당 여러 번 체결돼 그대로 넘기면 서버 줄(FH)과 화면이 그만큼 받는다.
# 종목마다 1초에 한 번만 넘긴다 — 그 사이 체결은 마지막 가격·시각으로 묶고 수량은 더한다(차트 거래량은 그대로 맞는다). 조용해지면 stream_loop 이 남은 것을 내보낸다
KR_EVERY = 1.0
KR_PEND, KR_SENT = {}, {}  # 종목 -> [가격, 시각 ms, 쌓인 수량] · 종목 -> 마지막으로 넘긴 때


def kr_flush(force=False):
    """묶어 둔 국내 체결 가운데 1초가 지난 것(force 면 전부)을 넘긴다 — 국내 웹소켓 스레드에서만 부른다"""
    now = time.time()
    if not KR_PEND: return
    rows = []
    for sym, (price, ms, vol) in list(KR_PEND.items()):
        if force or now - KR_SENT.get(sym, 0.0) >= KR_EVERY:
            rows.append((sym, price, ms, vol, "t")); KR_SENT[sym] = now; del KR_PEND[sym]
    if rows: _send_kr(rows)
