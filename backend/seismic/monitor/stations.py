# """강진 관측점 목록 읽기."""
# import json
# import os

# from app_paths import BASE
# from seismic.monitor.neighbors import neighbors

# # ---- 실시간 진도 (2026-10-26)
# POINTS_FILE = os.path.join(BASE, "atlas_data", "jp_quake", "points.json")
# PTS = {"list": None, "near": None, "error": "", "about": None}


# def points():
#     """관측점 목록과 NEAR_KM 안 이웃 (처음 한 번 읽는다)"""
#     if PTS["list"] is None and not PTS["error"]:
#         try:
#             d = json.load(open(POINTS_FILE, encoding="utf-8"))
#             lst = d["points"]  # [코드, 이름, 현 번호, 지역, 위도, 경도, x, y]
#             near = neighbors(lst)
#             PTS.update(list=lst, near=near, about=d.get("source", ""))
#         except Exception as e:
#             PTS["error"] = f"관측점 목록을 읽지 못했습니다 ({type(e).__name__})"
#     return PTS["list"]
