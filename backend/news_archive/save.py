# """기사 한 건 보관."""
# import os
# import time
# from urllib.parse import urlparse

# from news_archive.clock import clock_of, folder_of
# from news_archive.destination import destination
# from news_archive.document import make_page
# from news_archive.download import fetch
# from news_archive.index import index_add
# from news_archive.links import real_link
# from news_archive.raw import stage_raw
# from news_archive.recovery import failed_item
# from news_archive.state import HOST_BLOCKS, HOST_FAILS, STATE

# def save_item(root, item, keep_raw, photo_px=1440):
#     """기사 하나를 받아 저장한다. 돌려주는 것: 결과 글. 목록에도 한 줄 적는다"""
#     folder = folder_of(root, item["ts"])
#     os.makedirs(folder, exist_ok=True)
#     link, name, result, size = real_link(item["link"]), "", "", 0
#     host = urlparse(link or item["link"]).netloc
#     try:
#         if not link: result = "중계 주소라 원문을 받지 못함"
#         else:
#             raw, kind, final = fetch(link)
#             HOST_FAILS.pop(host, None); HOST_BLOCKS.pop(host, None)
#             if "html" not in kind and b"<html" not in raw[:2000].lower(): raise IOError("HTML이 아님")
#             page, n_lines, how = make_page(item, raw, final, photo_px)
#             name, path = destination(folder, item)
#             with open(path, "wb") as f: f.write(page)
#             size = len(page)
#             STATE["out_mb"] += size / 1e6
#             if keep_raw:
#                 stage_raw(root, item, raw)
#             result = "저장" if n_lines else "저장 (본문 없이 제목만)"
#             STATE["saved"] += 1; STATE["total_saved"] += 1
#             STATE["last"], STATE["last_at"] = name[:80], time.time()
#     except Exception as e:
#         result = failed_item(item, host, e)
#         if result is None:
#             return None
#     if not name and not result.startswith("받지"): STATE["skipped"] += 1
#     index_add(folder, [clock_of(item["ts"]), item["src"], item["title"], link or item["link"], name + ".html" if name else "", result, size // 1024, item["id"]])
#     return result
