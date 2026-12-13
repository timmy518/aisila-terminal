"""소셜 글 갱신·병합."""
import time
from concurrent.futures import ThreadPoolExecutor, wait
from urllib.parse import urlparse

from markets.cache import Cache
from social.catalog import FEEDS_SOCIAL
from social.fetcher import SOCIAL_STATE
from social.pacing import _fetch_social_paced
from social.throttle import SOCIAL_FIRST_GAP, SOCIAL_FIRST_GRPS, SOCIAL_SEND_GAP

SOCIAL_POOL = ThreadPoolExecutor(max_workers=8)  # 소셜 전용 일꾼 (10-28: 뉴스 피드 1,500개와 FEED_POOL 을 같이 쓰면 재시작 직후 소셜이 뒤로 밀렸다)


def load_social():
    now, due = time.time(), []
    cold = not any(s["items"] for s in SOCIAL_STATE.values())
    # 재시작하면 모든 계정을 바로 받기 시작한다 (10-28 사용자 "재시작때마다 소셜 바로받게끔 바꿔" — 전엔 주요 인물만 바로, 나머지는 20분 안에서 흩어 받아 트루스소셜만 보였다).
    # 다만 한 사이트에 한꺼번에 몰면 막히므로(09:43 재빌드: 블루스카이 447곳을 4개씩 → 오류 계정 151) 처음 받는 계정은 사이트마다 SOCIAL_FIRST_GAP 간격으로 차례를 정한다
    # — 화면에 기본으로 보이는 묶음(SOCIAL_FIRST_GRPS) 먼저. 동시 요청 수도 사이트마다 묶고(_fetch_social_paced), 막히면(401·403·429) _fetch_social 이 그 계정만 30분 쉰다
    turn = {}
    for feed in sorted((f for f in FEEDS_SOCIAL if f[1] not in SOCIAL_STATE), key=lambda f: f[3] not in SOCIAL_FIRST_GRPS):
        host = (urlparse(feed[1]).hostname or "").lower()
        gap = next((g for h, g in SOCIAL_FIRST_GAP.items() if host == h or host.endswith("." + h)), 0)
        k = turn.get(host, 0); turn[host] = k + 1
        SOCIAL_STATE[feed[1]] = {"items": [], "next": now + k * gap, "cond": {}, "error": None}
    for feed in FEEDS_SOCIAL:
        state = SOCIAL_STATE[feed[1]]
        if state["next"] <= now:
            state["next"] = now + 600  # 받는 중에 다시 걸리지 않게 (10-28 60→600초: 재시작 때 블루스카이 447곳을 4개씩 받으면 1분이 넘어, 다음 회차가 아직 차례를 기다리는 계정을 또 올려 두 번 받았다 — 소셜 창 지적. 받고 나면 _fetch_social 이 next 를 다시 정한다)
            due.append(feed)
    # 줄 세우기: 보낼 시각(사이트마다 k번째 × 간격) 순으로 넣어, 간격을 기다리는 블루스카이 일꾼들 뒤에 트루스소셜·블로그가 오래 묶이지 않게
    # (30분 쉰 계정 151곳이 한꺼번에 풀리면 블루스카이만 2분 넘게 줄을 선다)
    turn, keyed = {}, []
    for feed in due:
        host = (urlparse(feed[1]).hostname or "").lower()
        gap = next((g for h, g in SOCIAL_SEND_GAP.items() if host == h or host.endswith("." + h)), 0)
        k = turn.get(host, 0); turn[host] = k + 1
        keyed.append((k * gap, len(keyed), feed))
    due = [f for _, _, f in sorted(keyed)]
    wait([SOCIAL_POOL.submit(_fetch_social_paced, feed) for feed in due], timeout=30 if cold else 10)  # 처음 한 번은 30초까지 기다려 첫 화면부터 채운다
    seen, items = set(), []
    for it in sorted((i for s in list(SOCIAL_STATE.values()) for i in s["items"]), key=lambda i: -i["ts"]):
        if it["id"] in seen: continue
        seen.add(it["id"])
        items.append(it)
    return items


SOCIAL = Cache("소셜", load_social, 60)  # 뉴스 탭 '소셜·OSINT' (10-27)
