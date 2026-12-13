"""소셜 상태별 재시도 결정."""
from social.fetch_policy import SOCIAL_BSKY_GONE_REST
from social.platforms import BSKY
from social.throttle import _social_throttle


def handled_response(res, url, state, now, every):
    if res.status_code == 304:  # 바뀐 게 없음 — 계정이 살아 있으니 앞서 실패한 표시를 지운다 (안 지우면 새 글이 올라와 200 을 받을 때까지 오류 계정으로 센다)
        state.update(next=now + every, error=None)
        return True
    if res.status_code == 429:  # 너무 잦다: 이 계정만 30분 쉬던 것을 사이트 전체를 잠깐 멈추고 간격을 넓히는 것으로 (10-28 — 몰림 한 번에 블루스카이 192곳이 30분씩 빠졌다)
        state["next"], state["error"] = _social_throttle(url, res.headers.get("Retry-After")), "HTTP 429 (사이트 전체 잠깐 쉼)"
        return True
    if res.status_code == 400 and url.startswith(BSKY):  # 공개 API 가 계정을 못 찾음(이름이 바뀌었는데 did 를 아직 모름 · 지워진·정지된 계정) — 5분마다 헛요청하지 않게 쉰다 (소셜 창 제안)
        state["next"], state["error"] = now + SOCIAL_BSKY_GONE_REST, "HTTP 400 (계정을 못 찾음 — 6시간 쉼)"
        return True
    if res.status_code in (401, 403):  # 막는다는 뜻: 30분 쉰다
        state["next"], state["error"] = now + 1800, "HTTP " + str(res.status_code) + " (30분 쉬는 중)"
        return True
    return False
