"""종목 뉴스 병합."""
import re
from urllib.parse import quote

from markets.instruments import RE_KR_TICKER
from news.scripts import RE_HANGUL, RE_OTHER_SCRIPT
from news.sources.exceptions import GN_BLOCK
from news.sources.search import GN, GN_TAIL
from research.kr_news import korean_news
from research.rss import _rss_items
from research.workers import STOCK_POOL, _safe

def load_stock_news(sym):
    if RE_KR_TICKER.fullmatch(sym):
        return korean_news(sym)
    feeds = [(f"https://feeds.finance.yahoo.com/rss/2.0/headline?s={quote(sym)}&region=US&lang=en-US", "Yahoo Finance"),
             (f"{GN}/search?q={quote(sym + ' stock when:7d')}&{GN_TAIL}", None)]
    items, seen = [], set()
    for batch in STOCK_POOL.map(lambda feed: _safe(lambda: _rss_items(*feed), []), feeds):
        for it in batch:
            key = re.sub(r"\W+", "", it["title"]).lower()
            if key in seen or (it["src"] in GN_BLOCK) or RE_OTHER_SCRIPT.search(it["title"]): continue
            seen.add(key)
            items.append({**it, "lang": "ko" if RE_HANGUL.search(it["title"]) else "en"})
    if not items: raise RuntimeError("종목 뉴스 없음")
    return sorted(items, key=lambda i: -i["ts"])[:40]
