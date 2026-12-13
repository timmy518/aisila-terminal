# """기사 보관 폴더 준비 검사."""
# import os
# import shutil

# from news_archive.names import MARKER
# from news_archive.state import STATE


# def ready_folder(conf, stop):
#     root = str(conf.get("news_backup_dir") or "/news_backup")
#     STATE["dir"] = root
#     if conf.get("news_backup") is False: STATE["state"] = "꺼 둠 (news_backup: false)"; stop.wait(30); return None
#     if not os.path.isdir(root): STATE["state"] = "백업 폴더가 이어져 있지 않음 (docker-compose의 볼륨)"; stop.wait(60); return None
#     if not os.path.exists(os.path.join(root, MARKER)): STATE["state"] = f"이 폴더에 '{MARKER}'가 없어 쓰지 않음 (엉뚱한 폴더가 이어진 것일 수 있음)"; stop.wait(60); return None
#     free = shutil.disk_usage(root).free / 1e9
#     STATE["free_gb"] = round(free)
#     if free < float(conf.get("news_backup_min_free_gb") or 20): STATE["state"] = f"남은 공간 {free:.0f}GB — 멈춤"; stop.wait(120); return None
#     return root
