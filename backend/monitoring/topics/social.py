"""관제 소셜 화제."""
from monitoring.cache import cached
from monitoring.http import fetch

def live_social(q):
    """누리소통망의 지금 화제 (Bluesky, Mastodon). 나라 구분이 없는 전체 목록."""
    def make():
        out = {"bluesky": [], "mastodon": []}
        try: out["bluesky"] = [{"term": t.get("topic") or "", "link": "https://bsky.app" + (t.get("link") or "")} for t in fetch("https://public.api.bsky.app/xrpc/app.bsky.unspecced.getTrendingTopics", timeout=15).json().get("topics") or []]
        except Exception: pass
        try: out["mastodon"] = [{"term": "#" + t["name"], "link": t.get("url") or "", "uses": sum(int(h.get("uses") or 0) for h in (t.get("history") or [])[:2])} for t in fetch("https://mastodon.social/api/v1/trends/tags?limit=15", timeout=15).json()]
        except Exception: pass
        return out
    return cached("social", 900, make)
