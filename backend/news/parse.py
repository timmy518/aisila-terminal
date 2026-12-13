"""기사 정규화와 유효 시간."""
from news.placement import place_article
from news.publication import published_at
from news.attribution import attribution
import hashlib

from news.sources.exceptions import FLASH_FEEDS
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
        cat, core = place_article(title, link, sections, item_lang, default_cat, url)
        if not cat:
            dropped += 1
            continue
        item = {"id": hashlib.md5(link.encode()).hexdigest()[:10], "title": title, "link": link, "src": name,
                "lang": item_lang, "cat": cat, "ts": int(min(ts, now))}
        if not core: item["wide"] = 1  # 시장 탭에는 안 나가고 '뉴스' 탭에만 나가는 기사 (연예·스포츠, 국내 일반)
        elif url in FLASH_FEEDS: item["flash"] = 1  # 속보 전용 피드라도 연예·생활 기사까지 속보로 치지는 않는다
        items.append(item)
    return items, dropped, seen
