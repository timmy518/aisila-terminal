"""소셜 게시물 형식 변환."""
from social.bsky_posts import bluesky_posts
import html
import re
import xml.etree.ElementTree as ET

from social.platforms import BSKY, TG, TRUTH
from social.text import _social_text
from social.visibility import SocialNoAuth

# RE_TG_BLOCK = re.compile(r'<div class="tgme_widget_message_wrap.*?(?=<div class="tgme_widget_message_wrap|\Z)', re.S)
# RE_TG_TEXT = re.compile(r'<div class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>', re.S)
# RE_TG_TIME = re.compile(r'<time[^>]*datetime="([^"]+)"')
# RE_TG_POST = re.compile(r'data-post="([^"]+)"')
social_plat = lambda url: "tg" if url.startswith(TG) else "truth" if url.startswith(TRUTH) else "bsky" if url.startswith(BSKY) else "rss"


def _social_posts(url, res):
    """(본문, 링크, 시각 글) 목록. 트루스소셜·블루스카이(10-28 공개 API)는 JSON, 나머지는 RSS·Atom(제목이 있으면 제목, 없으면 본문 — Mastodon 글은 제목이 없다)"""
    if url.startswith(BSKY):
        return bluesky_posts(url, res)
#     if url.startswith(TG):
#         out = []
#         for blk in RE_TG_BLOCK.findall(res.text):
#             m_text, m_time, m_post = RE_TG_TEXT.search(blk), RE_TG_TIME.search(blk), RE_TG_POST.search(blk)
#             if m_text and m_time and m_post: out.append((_social_text(m_text.group(1)), "https://t.me/" + m_post.group(1), m_time.group(1)))
#         return out
    if url.startswith(TRUTH):
        out = []
        for s in res.json():
            src = s.get("reblog") or s
            text = _social_text(src.get("content")) or ("(사진·영상)" if src.get("media_attachments") else "")
            if s.get("reblog") and text: text = "↻ " + text  # 다른 계정 글을 다시 올린 것
            out.append((text, s.get("url") or src.get("url") or "", s.get("created_at") or ""))
        return out
    out = []
    for node in ET.fromstring(res.content).iter():
        if node.tag.split("}")[-1] not in ("item", "entry"): continue
        f = {}
        for c in node: f.setdefault(c.tag.split("}")[-1], (c.text or "").strip() or c.get("href", ""))
        text = _social_text(f.get("title")) or _social_text(f.get("description") or f.get("content") or f.get("summary"))
        out.append((text, html.unescape(f.get("link", "")), f.get("pubDate") or f.get("published") or f.get("updated") or ""))
    return out
