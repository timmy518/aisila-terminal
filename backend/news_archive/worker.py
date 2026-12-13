# """기사 보관 작업 조정."""
# import time

# from news_archive.clock import KST, day_of
# from news_archive.drain import drain
# from news_archive.location import ready_folder
# from news_archive.packing import pack_raw
# from news_archive.photo import photo_policy
# from news_archive.queue import enqueue
# from news_archive.restore import restore_seen
# from news_archive.rotation import rotate
# from news_archive.state import HOST_REST, STATE

# def run(stop, get_items, settings):
#     seen, queue, packed_day, today, tried_pillow = {}, [], "", "", False
#     while not stop.is_set():
#         try:
#             conf = settings() or {}
#             root = ready_folder(conf, stop)
#             if root is None:
#                 continue
#             now = time.time()
#             day = day_of(now)
#             today = rotate(today, day, now, seen)
#             restore_seen(root, now, seen)
#             enqueue(get_items, now, seen, queue)
#             keep_raw, until = conf.get("news_backup_raw") is not False, now + 20
#             photo_px, tried_pillow = photo_policy(conf, tried_pillow)
#             STATE["state"], STATE["error"] = "받는 중" if queue else "새 기사를 기다리는 중", ""
#             drain(stop, queue, until, root, keep_raw, photo_px)
#             STATE["queue"] = len(queue)
#             STATE["resting"] = {h: round((at - time.time()) / 60) for h, at in HOST_REST.items() if at > time.time()}
#             if not stop.is_set() and keep_raw and packed_day != day and time.gmtime(now + KST).tm_hour >= 1 and not queue:  # 새벽 1시 뒤, 밀린 것이 없을 때 어제 치를 묶는다
#                 packed_day = day
#                 pack_raw(root)
#         except Exception as e:
#             STATE["error"] = f"{type(e).__name__}: {str(e)[:120]}"
#             print(f"[news_backup] 실패: {STATE['error']}")
#             stop.wait(30)
#         stop.wait(5 if queue else 20)
