# """기사 보관 그림 처리기 로딩."""
# import importlib
# import os
# import subprocess
# import sys

# from app_paths import BASE

# # 사진을 줄여 담는 데 Pillow를 쓴다. 컨테이너 이미지에 없으면 이 폴더의 vendor에 받아 둔 것을 쓰고, 그것도 없으면 서버가 한 번 받아 둔다
# # (PyPI의 Pillow 10.4.0, 약 5MB. 이미지를 다시 빌드하지 않아도 재시작만으로 켜지게 하려는 것). 끝내 못 구하면 사진을 받은 그대로 담는다
# Image = ImageOps = None
# PIL_NOTE = ""
# VENDOR = os.path.join(BASE, "vendor")


# def load_pillow(install=False):
#     global Image, ImageOps, PIL_NOTE
#     if Image: return True
#     for step in ("이미지", "vendor", "받기"):
#         if step == "vendor" and VENDOR not in sys.path: sys.path.append(VENDOR)  # 뒤에 붙인다: 이미지에 깔린 것이 있으면 그것이 먼저
#         if step == "받기":
#             if not install: break
#             try: res = subprocess.run([sys.executable, "-m", "pip", "install", "--no-cache-dir", "--disable-pip-version-check", "--target", VENDOR, "Pillow==10.4.0"], capture_output=True, text=True, timeout=900)
#             except Exception as e: PIL_NOTE = "받지 못함: " + type(e).__name__; break
#             if res.returncode != 0: PIL_NOTE = "받지 못함: " + " ".join((res.stderr or res.stdout or "").split())[-160:]; break
#             importlib.invalidate_caches()
#         try:
#             from PIL import Image as image, ImageOps as ops
#             image.MAX_IMAGE_PIXELS = 60_000_000
#             Image, ImageOps, PIL_NOTE = image, ops, "" if step == "이미지" else "vendor 폴더에 받아 둔 것"
#             return True
#         except ImportError as e: PIL_NOTE = str(e)[:120]
#     return False


# load_pillow()
