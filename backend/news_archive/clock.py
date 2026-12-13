# """국내 기사 보관 날짜."""
# import os
# import time

# KST = 9 * 3600


# def day_of(ts): return time.strftime("%Y-%m-%d", time.gmtime(int(ts) + KST))


# def clock_of(ts): return time.strftime("%Y-%m-%d %H:%M", time.gmtime(int(ts) + KST))


# def folder_of(root, ts):
#     """그날의 폴더: 백업 폴더/2026/2026-10/2026-10-06 (사용자 지정)"""
#     t = time.gmtime(int(ts) + KST)
#     return os.path.join(root, time.strftime("%Y", t), time.strftime("%Y-%m", t), time.strftime("%Y-%m-%d", t))
