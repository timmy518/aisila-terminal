"""소셜 플랫폼별 게시물 요청."""
from markets.http import SESSION
from social.bluesky import _bsky_handle
from social.fetch_policy import BSKY_API
from social.identity import BSKY_DID
from social.platforms import BSKY


def request_posts(url, state):
    if url.startswith(BSKY):  # 블루스카이는 공개 API (위 BSKY_API) — 한 번 받은 계정은 did 로. ETag 가 없어 조건부 요청은 하지 않는다
        handle = _bsky_handle(url)
        res = SESSION.get(BSKY_API, params={"actor": BSKY_DID.get(handle, handle), "limit": 30, "filter": "posts_no_replies"}, timeout=8)
    else:
        res = SESSION.get(url, headers=state["cond"], timeout=8)
    return res
