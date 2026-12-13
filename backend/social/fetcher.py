"""소셜 계정 조회."""
import hashlib
import random
import time

from markets.http import SESSION
from news.times import _parse_date
from news.topics import _classify
from social.bluesky import _bsky_handle
from social.identity import BSKY_DID
from social.platforms import BSKY
from social.posts import SocialNoAuth, _social_posts, social_plat
from social.throttle import _social_throttle

from social.platforms import TG  # 게시본의 미리보기 차단 검사에 사용한다.
from social.fetch_policy import (
    BSKY_API,
    RE_ONLY_LINKS,
    SOCIAL_BSKY_GONE_REST,
    SOCIAL_MAX_AGE,
    SOCIAL_NOAUTH_REST,
)

SOCIAL_STATE = {}  # 주소 -> {items, next, cond, error}
def _fetch_social(feed):
    name, url, lang, grp, every = feed
    if url.startswith(TG): return  # 텔레그램 미리보기는 요청하지 않는다.
    state, now = SOCIAL_STATE[url], time.time()
    try:
        if url.startswith(BSKY):  # 블루스카이는 공개 API (위 BSKY_API) — 한 번 받은 계정은 did 로. ETag 가 없어 조건부 요청은 하지 않는다
            handle = _bsky_handle(url)
            res = SESSION.get(BSKY_API, params={"actor": BSKY_DID.get(handle, handle), "limit": 30, "filter": "posts_no_replies"}, timeout=8)
        else:
            res = SESSION.get(url, headers=state["cond"], timeout=8)
        if res.status_code == 304:  # 바뀐 게 없음 — 계정이 살아 있으니 앞서 실패한 표시를 지운다 (안 지우면 새 글이 올라와 200 을 받을 때까지 오류 계정으로 센다)
            state.update(next=now + every, error=None)
            return
        if res.status_code == 429:  # 너무 잦다: 이 계정만 30분 쉬던 것을 사이트 전체를 잠깐 멈추고 간격을 넓히는 것으로 (10-28 — 몰림 한 번에 블루스카이 192곳이 30분씩 빠졌다)
            state["next"], state["error"] = _social_throttle(url, res.headers.get("Retry-After")), "HTTP 429 (사이트 전체 잠깐 쉼)"
            return
        if res.status_code == 400 and url.startswith(BSKY):  # 공개 API 가 계정을 못 찾음(이름이 바뀌었는데 did 를 아직 모름 · 지워진·정지된 계정) — 5분마다 헛요청하지 않게 쉰다 (소셜 창 제안)
            state["next"], state["error"] = now + SOCIAL_BSKY_GONE_REST, "HTTP 400 (계정을 못 찾음 — 6시간 쉼)"
            return
        if res.status_code in (401, 403):  # 막는다는 뜻: 30분 쉰다
            state["next"], state["error"] = now + 1800, "HTTP " + str(res.status_code) + " (30분 쉬는 중)"
            return
        res.raise_for_status()
        posts = _social_posts(url, res)
    except SocialNoAuth:  # 로그인한 사람에게만 보이게 해 둔 계정 — 글을 쓰지 않고 하루 뒤 다시 본다
        state.update(items=[], next=now + SOCIAL_NOAUTH_REST, error="로그인해야 보이는 계정 (하루 쉼)")
        return
    except Exception as e:
        state["next"], state["error"] = now + 300, (type(e).__name__ + ": " + str(e))[:200]
        return
    items, plat = [], social_plat(url)
    for text, link, when in posts:
        ts = _parse_date(when, lang)
        if not text or not ts or not link.startswith(("http://", "https://")): continue
        if ts < now - SOCIAL_MAX_AGE or ts > now + 600: continue
        if text.startswith("@") or RE_ONLY_LINKS.fullmatch(text): continue  # 남의 글에 단 답글 · 주소만 있는 글
        title = text[:400]
        items.append({"id": hashlib.md5(link.encode()).hexdigest()[:10], "title": title, "link": link, "src": name, "lang": lang, "grp": grp, "plat": plat,
                      "cat": _classify(title, "general"), "ts": int(min(ts, now))})
    cond = {"If-None-Match": res.headers.get("ETag"), "If-Modified-Since": res.headers.get("Last-Modified")}
    state.update(items=items, cond={k: v for k, v in cond.items() if v}, error=None, next=now + every * random.uniform(0.85, 1.15))
