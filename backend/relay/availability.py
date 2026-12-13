"""중계 연결 대기 판정."""
import time

from relay.limits import GOOGLE_AFTER
from relay.state import STATE

def yahoo_down():
    """Yahoo에 GOOGLE_AFTER초 넘게 하나도 못 붙었는가 (새로 붙기 시작한 뒤 그만큼 지났고, 그동안 열린 연결이 없음).
    started 는 살아 있는 연결이 하나도 없을 때 새 연결을 열면서 적는다(want) — 서버를 켠 뒤 처음 부를 때와, 아무도 안 봐서 연결이 모두 닫힌 뒤 다시 부를 때.
    그래서 보는 화면이 없어 연결이 없던 것을 끊김으로 보지 않는다 (처음 부른 때만 적으면, 다시 볼 때마다 막 붙는 동안 구글 예비·토스 예비가 잠깐 돈다).
    막 붙는 동안 기다리는 20초의 까닭: 연결 한 번은 응답이 15초 없으면 실패로 끝나고(session 의 timeout=15), 실패 뒤엔 5초 쉬고 다시 붙는다(run) —
    20초면 첫 시도가 열렸거나, 실패하고 다음 시도가 막 시작된 때다. 보통은 몇 초 안에 열려 open_at 이 새로 적힌다.
    연결이 살아 있는 동안의 끊김·막힘(열렸다 끊김 · 열리지 못하고 다시 붙는 중)은 started 를 새로 적지 않으므로 마지막으로 열려 있던 때부터 20초 뒤에 알아챈다.
    늘어나는 것: 아무도 안 보는 사이에 Yahoo가 막혔다면, 다시 볼 때 예비 경로가 바로 돌지 않고 20초 뒤에 돈다
    (구글 20~22초 — 화면이 2초 안에 다시 부른다 · 토스 20~25초 — toss.us_loop 가 5초마다 살핀다)."""
    now = time.time()
    return bool(STATE["started"]) and now - STATE["started"] > GOOGLE_AFTER and now - STATE["open_at"] > GOOGLE_AFTER
