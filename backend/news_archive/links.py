# """기사 보관 주소 해석."""
# import base64
# import re

# def real_link(link):
#     """구글 뉴스의 중계 주소 가운데 원래 주소가 그대로 들어 있는 것은 풀어 준다. 못 풀면 None"""
#     if "news.google.com" not in link: return link
#     try:
#         code = link.split("/articles/")[1].split("?")[0]
#         blob = base64.urlsafe_b64decode(code + "=" * (-len(code) % 4))
#         found = re.search(rb"https?://[^\x00-\x20\x7f-\xff\"]+", blob)
#         return found.group(0).decode() if found else None
#     except Exception: return None
