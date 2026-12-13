"""미국 공시 본문 항목."""
import html
import re

from markets.http import SESSION

FILING_ITEMS = {}  # 나스닥 경유 8-K 문서의 주소 -> 항목 번호들. 낸 공시는 바뀌지 않으므로 한 번 읽으면 기억한다
FILING_ITEMS_MAX, FILING_ITEMS_PER = 3000, 8  # 기억하는 문서 수 · 한 종목에서 여는 8-K 수 (앞의 것부터)


def filing_items(link):
    # 게시용에서 웹 자동 수집 중지
    # """나스닥 경유의 8-K: 나스닥이 잇는 문서(quotemedia의 원문)를 열어 'Item 2.02' 같은 항목 번호를 읽는다 (SEC 직접 조회가 막혔을 때 항목 설명을 채우려고).
    # 9.01(첨부)은 거의 모든 8-K에 붙어 있어 뺀다. 못 읽으면 빈 목록 — 기억하지 않고 다음에 다시 연다"""
    # hit = FILING_ITEMS.get(link)
    # if hit is not None: return hit
    # try:
    #     res = SESSION.get(link, timeout=10)
    #     res.raise_for_status()
    #     text = html.unescape(re.sub(r"<[^>]+>", " ", res.text[:800_000]))  # '&#160;'처럼 적힌 띄어쓰기도 풀어야 'Item 2.02'가 읽힌다
    # except Exception: return []
    # items = sorted({x for x in re.findall(r"Item\s*([1-8]\.0\d)", text, re.I)})
    # if len(FILING_ITEMS) >= FILING_ITEMS_MAX: FILING_ITEMS.clear()
    # FILING_ITEMS[link] = items
    # return items
    return []
