# """보관 기사 본문 선택."""
# import re

# from news_archive.cleanup import _clean
# from news_archive.fusion import _fusion
# from news_archive.inner import _inner_text
# from news_archive.markup import _soup
# from news_archive.next_data import _next_data
# from news_archive.schema import _described
# from news_archive.tail import RE_PROSE, _trim_tail

# # 언론사들이 본문에 흔히 쓰는 틀. 새 언론사의 본문이 잘못 잡히면 여기에 그 틀의 이름을 더한다
# BODY_HINTS = ["[itemprop=articleBody]", "#articleBody", "#article-view-content-div", ".article_view", "#news_body_area", ".article-body", "#articeBody", ".news_cnt_detail_wrap", "#dic_area", ".story-news", "#textBody",
#               ".view_con", ".article_txt", "#article_body", ".art_txt", "#contents-article", ".article_body", "#newsContent", ".news_view", "#articleText", ".article-text", ".view_text", "#article_content", ".text_area",
#               ".article-view__body", "#news_content", ".newsct_article", "#article-body", ".article_content", ".view_content", "#CmAdContent", ".news_text", "#articleContent", ".detail_body", "#content_body",
#               ".rns_text", "#textinput", ".tp-article-body", ".article_body_wrap", ".entry-content", ".post-content", ".td-post-content",
#               # 2026-10-10에 더한 언론사들: KBS, 한국일보, 서울경제TV, 브릿지경제, BNT뉴스, 수원일보, VOA 한국어
#               "#cont_newstext", "#article-end-body", "#newsView", ".article_detail_area .news_content", ".body_wrap .content", ".art-main .body", "#article-content .wsw",
#               ".articleBody",  # 서울신문 연예(en.seoul.co.kr)
#               ".news-article"]  # 2026-10-11: TV리포트 (BBC 코리아는 틀 이름이 바뀌는 사이트라 '문장이 많은 덩어리'로 받는다)


# def body_lines(raw):
#     """본문만 추린다. 돌려주는 것: (줄들, 추린 방법).
#     차례: 문단이 나뉜 기사 설명 자료 → 언론사들이 흔히 쓰는 본문 틀 → 스크립트 자료 안의 본문 → 문단이 안 나뉜 기사 설명 자료 → 문장이 많고 링크가 적은 덩어리"""
#     soup = _soup(raw)
#     described = _described(soup)
#     if "\n" in described.strip(): return _clean(re.split(r"\n+", described)), "기사 설명 자료"
#     fusion = []  # 스크립트 자료 안의 본문 (스크립트를 지우기 전에 꺼내 둔다)
#     if b"Fusion.globalContent=" in raw: fusion = _clean(_fusion(str(soup)))
#     elif b"__NEXT_DATA__" in raw: fusion = _clean(_next_data(soup))
#     elif b"articleInnerTextContent" in raw: fusion = _clean(_inner_text(raw.decode("utf-8", "replace")))
#     inside = {id(up) for sel in BODY_HINTS for node in soup.select(sel) if len(node.get_text(strip=True)) >= 200 for up in node.parents}
#     for tag in soup(["script", "style", "noscript", "iframe", "nav", "footer", "header", "aside", "svg", "button", "figure", "select"]):
#         if tag.name == "header" and id(tag) in inside: continue  # 기사 전체가 header 안에 들어 있는 사이트 (주간한국): 본문 틀을 감싼 header는 지우지 않는다
#         tag.decompose()
#     found = [(len(node.get_text(strip=True)), sel, node) for sel in BODY_HINTS for node in soup.select(sel)]
#     if found:  # 본문 틀이 있으면 그것을 믿는다
#         size, sel, best = max(found, key=lambda x: x[0])
#         if size >= 40: return _trim_tail(_clean(best.get_text("\n", strip=True).split("\n"))), "본문 틀 " + sel
#     if fusion: return fusion, "스크립트 자료"
#     if described: return _clean(re.split(r"(?<=[다요]\.)\s{2,}", described)), "기사 설명 자료 (한 덩어리)"
#     if found: return [], "본문 없음"  # 본문 틀은 있는데 글이 거의 없다: 제목만 올라온 기사 (다른 덩어리를 본문으로 잘못 잡지 않는다)
#     best, score = None, 0
#     for node in soup.find_all(["article", "div", "section", "td"]):  # 문장으로 끝나는 줄(…다. …요.)이 많고 링크 글자가 적은 덩어리. 제목 목록 같은 것은 문장이 없어 걸러진다
#         text = node.get_text(" ", strip=True)
#         prose = len(RE_PROSE.findall(text))
#         s = prose * 60 + len(text) - 3 * sum(len(a.get_text(strip=True)) for a in node.find_all("a"))
#         if prose >= 3 and 200 < len(text) < 20000 and s > score: best, score = node, s
#     if best is None: return [], "본문 없음"
#     return _trim_tail(_clean(best.get_text("\n", strip=True).split("\n"))), "문장이 많은 덩어리"
