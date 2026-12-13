"""기사 정규화와 유효 시간."""
from news.publication import published_at
from news.attribution import attribution
import hashlib

from news.catalog import WIDE_FEEDS
from news.categories import RE_PHOTO, item_cat
from news.notices import _is_junk
from news.sources.exceptions import FLASH_FEEDS, MIXED_FEEDS
from news.xml_entries import xml_entries


def parse_entries(root, feed, state, now):
    src, url, lang, default_cat, _ = feed
    items, dropped = [], 0
    known, seen = state.get("seen"), {}  # 날짜만 주는 목록에서 기사를 처음 본 때. 서버가 켜지고 첫 수집이면 known은 None
    for f, sections in xml_entries(root):
        fields = attribution(f, src, url, lang)
        if fields is None: continue
        title, link, name, item_lang = fields
        ts = published_at(f, url, lang, title, link, now, known, seen)
        if ts is None: continue
        if default_cat == "soft":  # 연예·스포츠 구역 피드: 기사를 통째로 그 분류로 친다 (안내·홍보와 사진 설명은 다른 피드와 같이 뺀다)
            cat, core = (None, False) if _is_junk(title, link, item_lang) or RE_PHOTO.search(title) else ("soft", False)
        else:
            cat, core = item_cat(title, link, sections, item_lang, "general" if url in MIXED_FEEDS and default_cat == "market" else default_cat)
            if core and cat == "general" and url in WIDE_FEEDS: core = False  # 세계 매체 묶음(10-26)의 일반 기사는 '뉴스' 탭에만
        if not cat:
            dropped += 1
            continue
        item = {"id": hashlib.md5(link.encode()).hexdigest()[:10], "title": title, "link": link, "src": name,
                "lang": item_lang, "cat": cat, "ts": int(min(ts, now))}
        if not core: item["wide"] = 1  # 시장 탭에는 안 나가고 '뉴스' 탭에만 나가는 기사 (연예·스포츠, 국내 일반)
        elif url in FLASH_FEEDS: item["flash"] = 1  # 속보 전용 피드라도 연예·생활 기사까지 속보로 치지는 않는다
        items.append(item)
    return items, dropped, seen
