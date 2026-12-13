"""뉴스 검색 범위와 노출 개수."""
from markets.search_terms import search_terms
from news.service import NEWS_ALL, NEWS_SCOPE
from translation.cache import _tr_cache


def select_items(items, scope, q, limit):
    if scope != "all": items = [i for i in items if i["id"] in NEWS_SCOPE["core"]]
    elif q or limit > 3000: items = NEWS_ALL["items"] or items
    words = search_terms(q, 30)
    if words:
        ko = _tr_cache()  # 번역된 제목에서도 찾는다 (번역 파일을 읽어 둔 사전)
        hit = lambda i: any(w in f"{i['title']} {ko.get(i['title'], '') if i['lang'] != 'ko' else ''} {i['src']}".lower() for w in words)
        items = [i for i in items if hit(i)]
    if limit > 0: items = items[:min(limit, 15000)]
    return items
