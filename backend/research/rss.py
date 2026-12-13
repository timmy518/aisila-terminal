"""종목 뉴스 RSS 해석."""
import html
import re
import time
import xml.etree.ElementTree as ET

from markets.http import SESSION
from news.times import _parse_date

def _rss_items(url, source):
    res = SESSION.get(url, timeout=10)
    res.raise_for_status()
    out, now = [], time.time()
    for node in ET.fromstring(res.content).iter("item"):
        f = {c.tag.split("}")[-1]: (c.text or "").strip() for c in node}
        title = re.sub(r"\s+", " ", html.unescape(f.get("title", ""))).strip()
        name = source or f.get("source", "")
        if not source and name and title.endswith(" - " + name): title = title[:-len(name) - 3]
        ts = _parse_date(f.get("pubDate"), "en")
        link = f.get("link", "")
        if title and ts and link.startswith("https://") and ts > now - 14 * 86400: out.append({"title": title, "link": link, "src": name, "ts": int(min(ts, now))})
    return out
