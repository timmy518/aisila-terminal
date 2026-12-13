# """보관 기사 날짜별 압축."""
# import gzip
# import io
# import lzma
# import os
# import shutil
# import tarfile
# import time

# from news_archive.clock import KST
# from news_archive.names import RAW_DIR

# def pack_raw(root):
#     """지난 날짜의 원문(임시 폴더에 하나씩 gzip으로 둔 것)을 하루치씩 한 파일로 묶어 압축한다. 같은 언론사 쪽은 틀이 같아 묶으면 훨씬 작아진다"""
#     stage_root = os.path.join(root, RAW_DIR, "임시")
#     today = time.strftime("%Y-%m-%d", time.gmtime(time.time() + KST))
#     for day in sorted(os.listdir(stage_root)) if os.path.isdir(stage_root) else []:
#         stage = os.path.join(stage_root, day)
#         if day >= today or not os.path.isdir(stage): continue
#         home = os.path.join(root, RAW_DIR, day[:4], day[:7])  # 기사 폴더와 같은 식으로 해 / 달
#         os.makedirs(home, exist_ok=True)
#         target = os.path.join(home, day + ".tar.xz")
#         if os.path.exists(target): target = os.path.join(home, day + " (" + str(int(time.time())) + ").tar.xz")
#         with lzma.open(target + ".part", "wb", preset=6) as out, tarfile.open(fileobj=out, mode="w|") as tar:
#             for name in sorted(os.listdir(stage)):  # 이름이 언론사로 시작하므로 같은 언론사끼리 붙는다
#                 with gzip.open(os.path.join(stage, name), "rb") as f: body = f.read()
#                 info = tarfile.TarInfo(name[:-3])
#                 info.size, info.mtime = len(body), int(os.path.getmtime(os.path.join(stage, name)))
#                 tar.addfile(info, io.BytesIO(body))
#         os.replace(target + ".part", target)
#         shutil.rmtree(stage)  # 묶음을 다 만든 뒤에만 임시 파일을 치운다
#         print(f"[news_backup] 원문 묶음 {day}: {os.path.getsize(target) // 1024}KB")
