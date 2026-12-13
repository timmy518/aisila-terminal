"""기사 분류와 주요 뉴스 포함 여부."""
from news.catalog import WIDE_FEEDS
from news.categories import RE_PHOTO, item_cat
from news.notices import _is_junk
from news.sources.exceptions import MIXED_FEEDS


def place_article(title, link, sections, item_lang, default_cat, url):
    if default_cat == "soft":  # 연예·스포츠 구역 피드: 기사를 통째로 그 분류로 친다 (안내·홍보와 사진 설명은 다른 피드와 같이 뺀다)
        cat, core = (None, False) if _is_junk(title, link, item_lang) or RE_PHOTO.search(title) else ("soft", False)
    else:
        cat, core = item_cat(title, link, sections, item_lang, "general" if url in MIXED_FEEDS and default_cat == "market" else default_cat)
        if core and cat == "general" and url in WIDE_FEEDS: core = False  # 세계 매체 묶음(10-26)의 일반 기사는 '뉴스' 탭에만
    return cat, core
