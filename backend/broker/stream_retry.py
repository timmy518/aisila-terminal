"""토스 연결 오류별 재시도 정책."""
from broker.errors import TossError
from broker.state import TOKEN, TOKEN_LOCK


def retry_delay(e, ws_tok, back):
    wait = back
    if isinstance(e, TossError) and e.code == "401":
        with TOKEN_LOCK:  # 토큰이 죽었다 → 다음에 새로 (이 연결이 쓴 토큰일 때만 — 다른 스레드가 이미 새로 받았으면 그대로, 11-06)
            if TOKEN["value"] == ws_tok: TOKEN.update(value="", until=0.0)
    if isinstance(e, TossError) and e.code == "403": wait = 300  # 허용 IP 문제 — 사람이 고칠 때까지 5분마다만
    return wait
