"""소셜 RSS와 Atom 항목 해석."""
import html
import xml.etree.ElementTree as ET

from social.text import _social_text


def xml_posts(content):
    out = []
    for node in ET.fromstring(content).iter():
        if node.tag.split("}")[-1] not in ("item", "entry"): continue
        f = {}
        for c in node: f.setdefault(c.tag.split("}")[-1], (c.text or "").strip() or c.get("href", ""))
        text = _social_text(f.get("title")) or _social_text(f.get("description") or f.get("content") or f.get("summary"))
        out.append((text, html.unescape(f.get("link", "")), f.get("pubDate") or f.get("published") or f.get("updated") or ""))
    return out
