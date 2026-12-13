"""소셜 계정 조회."""
from social.records import post_records
from social.response import handled_response
from social.request import request_posts
import random
import time

from markets.http import SESSION
from social.platforms import BSKY
from social.posts import SocialNoAuth, _social_posts

from social.platforms import TG  # 게시본의 미리보기 차단 검사에 사용한다.
from social.fetch_policy import SOCIAL_NOAUTH_REST

SOCIAL_STATE = {}  # 주소 -> {items, next, cond, error}
def _fetch_social(feed):
    name, url, lang, grp, every = feed
    if url.startswith(TG): return  # 텔레그램 미리보기는 요청하지 않는다.
    state, now = SOCIAL_STATE[url], time.time()
    try:
        res = request_posts(url, state)
        if handled_response(res, url, state, now, every):
            return
        res.raise_for_status()
        posts = _social_posts(url, res)
    except SocialNoAuth:  # 로그인한 사람에게만 보이게 해 둔 계정 — 글을 쓰지 않고 하루 뒤 다시 본다
        state.update(items=[], next=now + SOCIAL_NOAUTH_REST, error="로그인해야 보이는 계정 (하루 쉼)")
        return
    except Exception as e:
        state["next"], state["error"] = now + 300, (type(e).__name__ + ": " + str(e))[:200]
        return
    items = post_records(posts, name, url, lang, grp, now)
    cond = {"If-None-Match": res.headers.get("ETag"), "If-Modified-Since": res.headers.get("Last-Modified")}
    state.update(items=items, cond={k: v for k, v in cond.items() if v}, error=None, next=now + every * random.uniform(0.85, 1.15))
