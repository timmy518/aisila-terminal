# """기사 페이지 속성 읽기."""
# import json

# from bs4 import BeautifulSoup

# def _next_data(soup):
#     """뉴스1처럼 본문을 화면 그리는 자료(__NEXT_DATA__)의 글 조각(contentArrange)으로 넣어 두는 쪽"""
#     node = soup.find("script", id="__NEXT_DATA__")
#     try: parts = json.loads(node.string)["props"]["pageProps"]["articleView"]["contentArrange"]
#     except Exception: return []
#     return [BeautifulSoup(str(el.get("content") or ""), "lxml").get_text(" ", strip=True) for el in parts if isinstance(el, dict) and el.get("type") == "text"]
