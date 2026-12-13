# """기사 설명 자료 읽기."""
# import json

# def _described(soup):
#     """기사 설명 자료(JSON-LD)에 든 본문. 없으면 빈 글"""
#     for script in soup.find_all("script", type="application/ld+json"):
#         try: data = json.loads(script.string or "")
#         except Exception: continue
#         stack = [data]
#         while stack:
#             x = stack.pop()
#             if isinstance(x, list): stack += x
#             elif isinstance(x, dict):
#                 if isinstance(x.get("articleBody"), str) and len(x["articleBody"]) > 300: return x["articleBody"]
#                 stack += [v for v in x.values() if isinstance(v, (dict, list))]
#     return ""
