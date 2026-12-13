# """보관 기사 HTML 구성."""
# import re
# import time

# from news_archive.body import body_lines
# from news_archive.clock import clock_of
# from news_archive.cover import cover
# from news_archive.template import PAGE, esc

# def make_page(item, raw, final_url, photo_px=1440):
#     """본문과 대표 사진 한 장을 넣은 HTML 한 파일. 돌려주는 것: (내용, 본문 줄 수, 추린 방법)"""
#     photo = cover(raw, final_url, photo_px)
#     lines, how = body_lines(raw)
#     body_html = "".join("<p>" + esc(line) + "</p>" for line in lines) or "<p class=note>본문 없이 제목만 올라온 기사입니다 (속보 등).</p>"
#     fill = {"__TITLE__": esc(item["title"]), "__SRC__": esc(item["src"]), "__WHEN__": clock_of(item["ts"]), "__PHOTO__": photo, "__BODY__": body_html, "__LINK__": esc(final_url),
#             "__SAVED__": clock_of(time.time()), "__HOW__": esc(how)}
#     return re.sub("__[A-Z]+__", lambda m: fill[m.group(0)], PAGE).encode("utf-8"), len(lines), how
