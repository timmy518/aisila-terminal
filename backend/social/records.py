"""소셜 게시물 표시 항목."""
import hashlib

from news.times import _parse_date
from news.topics import _classify
from social.fetch_policy import RE_ONLY_LINKS, SOCIAL_MAX_AGE
from social.posts import social_plat


def post_records(posts, name, url, lang, grp, now):
    items, plat = [], social_plat(url)
    for text, link, when in posts:
        ts = _parse_date(when, lang)
        if not text or not ts or not link.startswith(("http://", "https://")): continue
        if ts < now - SOCIAL_MAX_AGE or ts > now + 600: continue
        if text.startswith("@") or RE_ONLY_LINKS.fullmatch(text): continue  # 남의 글에 단 답글 · 주소만 있는 글
        title = text[:400]
        items.append({"id": hashlib.md5(link.encode()).hexdigest()[:10], "title": title, "link": link, "src": name, "lang": lang, "grp": grp, "plat": plat,
                      "cat": _classify(title, "general"), "ts": int(min(ts, now))})
    return items
