"""소셜 조회 동시성 제어."""
import threading
import time

from social.fetcher import SOCIAL_STATE, _fetch_social
from social.hosts import _host_val, _social_host
from social.throttle import (
    SOCIAL_GAP_EASE,
    SOCIAL_GAP_NOW,
    SOCIAL_HOST_PAR,
    SOCIAL_NEXT_AT,
    SOCIAL_PAUSE,
    SOCIAL_SEM,
    SOCIAL_SEM_LOCK,
    SOCIAL_SEND_GAP,
)

def _fetch_social_paced(feed):
    host = _social_host(feed[1])
    base = _host_val(SOCIAL_SEND_GAP, host, 0)
    state = SOCIAL_STATE[feed[1]]
    with SOCIAL_SEM_LOCK:
        sem = SOCIAL_SEM.setdefault(host, threading.Semaphore(_host_val(SOCIAL_HOST_PAR, host, 2)))
        if SOCIAL_PAUSE.get(host, 0.0) > time.time():  # 429 로 사이트가 멈춘 중: 일꾼을 붙잡고 기다리지 않고 멈춤이 끝나면 다시 차례
            state["next"] = SOCIAL_PAUSE[host]
            return
        gap = max(base, SOCIAL_GAP_NOW.get(host, 0.0))
        at = max(time.time(), SOCIAL_NEXT_AT.get(host, 0.0)) if gap else 0.0  # 이 요청을 보낼 시각을 잡아 두고 다음 자리는 간격만큼 뒤로
        if gap: SOCIAL_NEXT_AT[host] = at + gap
    if at: time.sleep(max(0.0, at - time.time()))
    if SOCIAL_PAUSE.get(host, 0.0) > time.time():  # 기다리는 사이 멈춤이 걸렸으면 보내지 않는다
        state["next"] = SOCIAL_PAUSE[host]
        return
    with sem: _fetch_social(feed)
    if base and not state.get("error"):
        with SOCIAL_SEM_LOCK:
            g = SOCIAL_GAP_NOW.get(host, 0.0)
            if g > base: SOCIAL_GAP_NOW[host] = max(base, g * SOCIAL_GAP_EASE)
