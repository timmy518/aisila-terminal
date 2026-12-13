"""소셜 제공처 요청 간격."""
import threading
import time

from social.hosts import _host_val, _social_host

SOCIAL_HOST_PAR = {"bsky.app": 2}  # 한 곳에 동시에 보내는 요청 수 (그 밖의 곳은 2) — 10-28 09:43 재빌드 때 블루스카이 4개씩이면 첫 회차에 막혀(오류 계정 31→151, 블루스카이 글 3,660→2,081) 2로
SOCIAL_FIRST_GAP = {"bsky.app": 1.0}  # 초: 재시작 첫 회차에 한 곳의 계정들을 이 간격으로 차례로 받는다 (블루스카이 447곳 약 7분 — 평소 돌 때와 비슷한 빠르기)
SOCIAL_FIRST_GRPS = ("figures", "alert", "osint", "monitor", "finance", "corp")  # 첫 회차에 먼저 받는 묶음 (소셜 화면에 기본으로 보이는 것들)
SOCIAL_SEND_GAP = dict(SOCIAL_FIRST_GAP)  # 초: 한 곳에 요청을 보내는 최소 간격 — load_social 은 1분마다 돌아 차례가 온 계정이 한꺼번에 줄에 오르므로(블루스카이 약 60곳) 보낼 때도 띄운다 (소셜 창 지적)
SOCIAL_SEM, SOCIAL_SEM_LOCK, SOCIAL_NEXT_AT = {}, threading.Lock(), {}
# 429 가 오면 (10-28 사용자 승인 권고안): 그 사이트 전체를 SOCIAL_429_PAUSE 초 멈추고(10분 안에 거듭되면 두 배씩, SOCIAL_429_PAUSE_MAX 까지 · Retry-After 가 더 길면 그만큼)
# 보내는 간격을 1.5배로 넓힌다(기본 간격의 SOCIAL_GAP_MAX_X 배까지). 받기가 잘 될 때마다 간격을 SOCIAL_GAP_EASE 배씩 기본 간격까지 되돌린다(블루스카이 4초→1초 약 140번).
SOCIAL_429_PAUSE, SOCIAL_429_PAUSE_MAX, SOCIAL_GAP_MAX_X, SOCIAL_GAP_EASE = 60, 900, 4, 0.99
SOCIAL_PAUSE, SOCIAL_GAP_NOW, SOCIAL_429 = {}, {}, {}  # 사이트 -> 멈춤이 끝나는 시각 · 지금 간격 · (10분 안에 거듭 막힌 횟수, 마지막 시각)


def _social_throttle(url, retry_after=None):
    """429 를 받은 사이트를 멈춘다. 멈춤이 끝나는 시각을 돌려준다(그 계정은 그때 다시 차례)."""
    host, now = _social_host(url), time.time()
    with SOCIAL_SEM_LOCK:
        if SOCIAL_PAUSE.get(host, 0.0) > now: return SOCIAL_PAUSE[host]  # 이미 멈춘 중 — 같이 나갔던 요청들의 429 는 한 번으로 친다
        n, last = SOCIAL_429.get(host, (0, 0.0))
        n = n + 1 if now - last < 600 else 1
        SOCIAL_429[host] = (n, now)
        pause = min(SOCIAL_429_PAUSE * 2 ** (n - 1), SOCIAL_429_PAUSE_MAX)
        try: pause = max(pause, min(float(retry_after), 3600.0))
        except (TypeError, ValueError): pass
        SOCIAL_PAUSE[host] = now + pause
        SOCIAL_NEXT_AT[host] = max(SOCIAL_NEXT_AT.get(host, 0.0), now + pause)
        base = _host_val(SOCIAL_SEND_GAP, host, 0)
        if base: SOCIAL_GAP_NOW[host] = min(max(SOCIAL_GAP_NOW.get(host, base), base) * 1.5, base * SOCIAL_GAP_MAX_X)
        print(f"[market] 소셜 {host} 429 — {int(pause)}초 멈춤(10분 안 {n}번째), 간격 {SOCIAL_GAP_NOW.get(host, base):.1f}초", flush=True)
        return SOCIAL_PAUSE[host]
