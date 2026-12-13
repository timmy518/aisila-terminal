# """기사 Fusion 자료 해석."""
# import json

# from bs4 import BeautifulSoup

# def _fusion(html):
#     """조선일보처럼 본문을 스크립트 자료(Fusion.globalContent)에 넣어 두고 화면에서 그리는 쪽: 그 자료의 글 조각들을 꺼낸다"""
#     at = html.find("Fusion.globalContent=")
#     if at < 0: return []
#     try: data, _ = json.JSONDecoder().raw_decode(html, at + len("Fusion.globalContent="))
#     except ValueError: return []
#     return [BeautifulSoup(str(el.get("content") or ""), "lxml").get_text(" ", strip=True) for el in data.get("content_elements") or [] if isinstance(el, dict) and el.get("type") == "text"]
