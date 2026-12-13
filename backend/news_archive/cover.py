# """기사 대표 그림 처리."""
# from urllib.parse import urljoin

# from news_archive import pictures
# from news_archive.download import fetch
# from news_archive.inline import image_uri
# from news_archive.markup import _soup
# from news_archive.reduce import shrink
# from news_archive.template import esc


# def cover(raw, final_url, photo_px):
#     soup = _soup(raw)
#     og, photo = soup.find("meta", property="og:image"), ""
#     if og and og.get("content"):
#         try:
#             body, kind, _ = fetch(urljoin(final_url, og["content"].strip()), final_url, 12_000_000 if pictures.Image and photo_px else 4_000_000)  # 줄여 담을 수 있으면 큰 원본도 받는다
#             small, kind = shrink(body, kind, photo_px)
#             mark = ' data-reduced="' + str(photo_px) + '"' if len(small) < len(body) else ""  # 줄여 담은 사진이라는 표시 (다시 줄이지 않게)
#             if len(small) > 500: photo = '<img src="' + image_uri(small, kind) + '" alt=""' + mark + '>'
#         except Exception as e: photo = "<p class=note>대표 사진을 받지 못했습니다 (" + esc(e) + ")</p>"
#     return photo
