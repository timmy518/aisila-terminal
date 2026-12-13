# """기사 보관 대기열 처리."""
# import os
# import time
# from urllib.parse import urlparse

# from news_archive.clock import clock_of, folder_of
# from news_archive.hosts import server_of
# from news_archive.index import index_add
# from news_archive.save import save_item
# from news_archive.state import HOST_NEXT, HOST_REST, STATE


# def drain(stop, queue, until, root, keep_raw, photo_px):
#     while queue and not stop.is_set() and time.time() < until:  # 20초 동안: 지금 받아도 되는 사이트의 기사를 앞에서부터
#         t = time.time()
#         pick = next((i for i, it in enumerate(queue[:300]) if it.get("_after", 0) <= t and HOST_NEXT.get(server_of(urlparse(it["link"]).netloc), 0) <= t), None)
#         if pick is None: stop.wait(0.5); continue
#         item = queue.pop(pick)
#         host = urlparse(item["link"]).netloc
#         if HOST_REST.get(host, 0) > t:  # 쉬는 중인 사이트의 기사는 받지 않고 목록에만 적는다
#             folder = folder_of(root, item["ts"])
#             os.makedirs(folder, exist_ok=True)
#             index_add(folder, [clock_of(item["ts"]), item["src"], item["title"], item["link"], "", "사이트가 받아 주지 않아 건너뜀", 0, item["id"]])
#             STATE["skipped"] += 1
#             continue
#         HOST_NEXT[server_of(host)] = t + 3
#         if save_item(root, item, keep_raw, photo_px) is None: queue.append(item)  # 다시 해 볼 것
