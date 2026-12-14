"""Canada Gazette issue index. No notices, personal records or article bodies."""
from datetime import timezone
from email.utils import parsedate_to_datetime
import re
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

from public_sources.errors import SourceError
from public_sources.transport import fetch

PARTS = {"p1":"제1부 · 공고와 입법예고", "p2":"제2부 · 규정", "en-ls":"제3부 · 법률"}
_DIRECTORY = {"p1":"p1", "p2":"p2", "en-ls":"p3"}


def _issue(node, part):
    url = urlsplit((node.findtext("link") or "").strip())
    path = url.path
    if (url.netloc not in ("gazette.gc.ca", "www.gazette.gc.ca")
            or url.scheme != "https" or url.query or url.fragment or ".." in path
            or not path.startswith("/rp-pr/" + _DIRECTORY[part] + "/")
            or not re.fullmatch(r"/rp-pr/p[123]/[0-9]{4}/[A-Za-z0-9_/-]{1,150}\.(?:html|pdf)", path)):
        return None
    title = " ".join((node.findtext("title") or "").split())
    if not re.match(r"^Canada Gazette\b", title, flags=re.I) or len(title) > 200:
        return None
    try:
        date = parsedate_to_datetime(node.findtext("pubDate") or "")
        if not date.tzinfo:
            return None
    except (ValueError, TypeError, OverflowError):
        return None
    return {
        "key": path, "title": title, "url": "https://gazette.gc.ca" + path,
        "date": date.astimezone(timezone.utc).isoformat(timespec="seconds"),
        "fields": {"부문": PARTS[part], "형식": "PDF" if path.endswith(".pdf") else "HTML"},
    }


def parse_feed(raw, part):
    if part not in PARTS:
        raise SourceError("input")
    try:
        text = raw.decode("utf-8-sig")
        if re.search(r"<!\s*(?:ENTITY|DOCTYPE)|\x00", text, re.I):
            raise SourceError("format")
        root = ET.fromstring(text)
    except (ValueError, ET.ParseError):
        raise SourceError("format") from None
    if root.tag != "rss" or root.find("./channel") is None:
        raise SourceError("format")
    items = root.findall("./channel/item")
    results = {}
    for node in items[:1200]:
        try:
            item = _issue(node, part)
        except (ValueError, OverflowError):
            continue
        if item and (item["key"] not in results or results[item["key"]]["date"] < item["date"]):
            results[item["key"]] = item
    if items and not results:
        raise SourceError("format")
    return sorted(results.values(), key=lambda x:x["date"], reverse=True)[:80]


def lookup(query, credential):
    if query not in PARTS:
        raise SourceError("input")
    raw = fetch("gazette", "/rss/" + query + "-eng.xml")
    return {"records": parse_feed(raw, query), "caption": PARTS[query] + " · 최근 최대 80건 · 발행 시각 UTC"}
