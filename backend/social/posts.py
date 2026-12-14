"""소셜 게시물 형식 변환."""
from social.xml_posts import xml_posts
from social.truth_posts import truth_posts
from social.bsky_posts import bluesky_posts
import re

from social.platforms import BSKY, TG, TRUTH
from social.text import _social_text
from social.visibility import SocialNoAuth

__all__ = ["SocialNoAuth", "social_plat"]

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
        return truth_posts(res)
    return xml_posts(res.content)
