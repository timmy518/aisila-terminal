"""토스 연결 하나에서 마지막으로 선언한 종목과 응답의 종목명 대응."""
import json

from broker.channels import CHANNEL, DECL, STREAMS, SUBS


class Declaration:
    def __init__(self, kind):
        self.kind = kind
        self.codes = None
        self.sent_at = 0.0
        self.names = {}

    def reset(self):
        # 재연결 직후에도 직전 전송으로부터 1초 간격을 지킨다.
        self.codes = None

    def update(self, ws, want, now):
        kind = self.kind
        state = STREAMS[kind]
        codes = sorted(want)
        if codes == self.codes and not state.get("redeclare"):
            return
        if now - self.sent_at < 1.0:
            return
        message = [{"type": CHANNEL[kind], "codes": codes}] if codes else []
        ws.send(json.dumps(message))
        self.codes, self.sent_at, self.names = codes, now, dict(want)
        state["codes"], state["redeclare"] = len(codes), False
        DECL[kind] = set(codes)
        if not codes:
            state["subscribed"] = 0
            SUBS[kind] = set()
