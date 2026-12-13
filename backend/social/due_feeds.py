"""소셜 재조회 대상의 중복 예약 방지."""


def reserve_due(feeds, states, now):
    due = []
    for feed in feeds:
        state = states[feed[1]]
        if state["next"] <= now:
            state["next"] = now + 600  # 받는 중에 다시 걸리지 않게 (10-28 60→600초: 재시작 때 블루스카이 447곳을 4개씩 받으면 1분이 넘어, 다음 회차가 아직 차례를 기다리는 계정을 또 올려 두 번 받았다 — 소셜 창 지적. 받고 나면 _fetch_social 이 next 를 다시 정한다)
            due.append(feed)
    return due
