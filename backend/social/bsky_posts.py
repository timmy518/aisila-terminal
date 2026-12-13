"""블루스카이 게시물 해석."""
from social.bluesky import _bsky_handle, _bsky_text
from social.identity import _bsky_did_keep
from social.platforms import BSKY
from social.text import _social_text
from social.visibility import SocialNoAuth


def bluesky_posts(url, res):
    out = []
    for x in res.json().get("feed") or []:
        p = x.get("post") or {}
        a, uri = p.get("author") or {}, p.get("uri") or ""
        if x.get("reason") or "/app.bsky.feed.post/" not in uri: continue  # 다시 올린 글은 뺀다(웹 RSS 도 뺐다) — 남의 글이라 아래 라벨 보기보다 먼저
        if any(lb.get("val") == "!no-unauthenticated" for lb in a.get("labels") or []): raise SocialNoAuth()
        _bsky_did_keep(_bsky_handle(url), a.get("did"))
        rec = p.get("record") or {}
        out.append((_social_text(_bsky_text(rec)), BSKY + (a.get("handle") or _bsky_handle(url)) + "/post/" + uri.rsplit("/", 1)[-1], rec.get("createdAt") or p.get("indexedAt") or ""))
    return out
