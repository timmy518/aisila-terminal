"""소셜 첫 조회 순서."""
from social.throttle import SOCIAL_FIRST_GAP, SOCIAL_FIRST_GRPS
from social.turns import turn_delay


def initialize_feeds(feeds, states, now):
    # 재시작하면 모든 계정을 바로 받기 시작한다 (10-28 사용자 "재시작때마다 소셜 바로받게끔 바꿔" — 전엔 주요 인물만 바로, 나머지는 20분 안에서 흩어 받아 트루스소셜만 보였다).
    # 다만 한 사이트에 한꺼번에 몰면 막히므로(09:43 재빌드: 블루스카이 447곳을 4개씩 → 오류 계정 151) 처음 받는 계정은 사이트마다 SOCIAL_FIRST_GAP 간격으로 차례를 정한다
    # — 화면에 기본으로 보이는 묶음(SOCIAL_FIRST_GRPS) 먼저. 동시 요청 수도 사이트마다 묶고(_fetch_social_paced), 막히면(401·403·429) _fetch_social 이 그 계정만 30분 쉰다
    turn = {}
    for feed in sorted((f for f in feeds if f[1] not in states), key=lambda f: f[3] not in SOCIAL_FIRST_GRPS):
        delay = turn_delay(feed[1], turn, SOCIAL_FIRST_GAP)
        states[feed[1]] = {"items": [], "next": now + delay, "cond": {}, "error": None}
