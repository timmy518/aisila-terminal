"""관제 검색어 RSS."""
import html
import re

from monitoring.cache import cached
from monitoring.http import fetch

def trends(geo):
    """그 나라의 지금 인기 검색어 (Google Trends)."""
    def make():
        out = []
        for m in re.finditer(r"<item>(.*?)</item>", fetch(f"https://trends.google.com/trending/rss?geo={geo}", timeout=20).text, re.S):
            get = lambda tag: html.unescape(html.unescape(re.sub(r"<!\[CDATA\[|\]\]>", "", (re.search(f"<{tag}>(.*?)</{tag}>", m.group(1), re.S) or [None, ""])[1]))).strip()
            out.append({"term": get("title"), "traffic": get("ht:approx_traffic"), "news": get("ht:news_item_title"), "link": get("ht:news_item_url"), "src": get("ht:news_item_source")})
        return out[:20]
    return cached(f"trends:{geo}", 1800, make)
