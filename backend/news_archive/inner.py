# """기사 내부 본문 해석."""
# import json
# import re

# def _inner_text(html):
#     """JTBC처럼 본문 글을 화면 그리는 자료의 articleInnerTextContent에 넣어 두는 쪽"""
#     found = re.search(r'"articleInnerTextContent":"((?:[^"\\]|\\.)*)"', html)
#     try: return json.loads('"' + found.group(1) + '"').split("\n") if found else []
#     except ValueError: return []
