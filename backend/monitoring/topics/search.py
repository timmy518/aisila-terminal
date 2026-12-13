"""관제 인물 기사 검색."""
import html
import re
from urllib.parse import quote

from monitoring.http import fetch
from monitoring.records import rfc_time

def google_news(query, locale):
    """구글 뉴스 검색 피드: 최근 3일의 기사 제목들."""
    text = fetch(f"https://news.google.com/rss/search?q={quote(query + ' when:3d')}&{locale}", timeout=20).text
    out = []
    for m in re.finditer(r"<item>(.*?)</item>", text, re.S):
        get = lambda tag: html.unescape((re.search(f"<{tag}[^>]*>(.*?)</{tag}>", m.group(1), re.S) or [None, ""])[1]).strip()
        src = get("source")
        out.append({"title": re.sub(r"\s+-\s+" + re.escape(src) + r"$", "", get("title")) if src else get("title"), "link": get("link"), "src": src, "ts": rfc_time(get("pubDate"))})
    return sorted(out, key=lambda a: -a["ts"])[:25]
