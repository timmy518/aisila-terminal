"""번역 제목별 원문 정보."""
from news.service import NEWS, NEWS_ALL, NEWS_SCOPE
from social.service import SOCIAL


def title_sources():
    soc = SOCIAL  # 소셜 글(10-27)도 언어를 알아야 Apps Script가 원문 언어를 맞게 받는다
    lang_of = {i["title"]: i["lang"] for i in list(NEWS_ALL["items"] or NEWS.data or []) + list(soc.data or [])}
    market_titles = {i["title"] for i in (NEWS.data or []) if i.get("id") in NEWS_SCOPE["core"]}  # 시장 탭 기사 (claude_mode "mixed" 일 때만 Sonnet 으로)
    # 소셜 글은 뉴스 제목과 따로 묶고 전문 번역 지시문으로 (10-28 소셜 창 확인: 제목용 지시문이 여러 문장 글을 한 줄로 줄여 숫자가 빠지고, 같은 묶음의 멀쩡한 뉴스까지 통째로 제미나이로 갔다)
    social = {i["title"] for i in (soc.data or [])}
    return lang_of, market_titles, social
