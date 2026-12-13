# """보관 기사 그림 크기 설정."""
# from news_archive import pictures
# from news_archive.state import STATE


# def photo_policy(conf, tried_pillow):
#     try: photo_px = max(0, int(conf.get("news_backup_photo_px", 1440)))
#     except (TypeError, ValueError): photo_px = 1440
#     if photo_px and not pictures.Image and not tried_pillow:  # 사진을 줄이려는데 Pillow가 없다: 한 번만 받아 본다
#         tried_pillow = True
#         STATE["photo"] = "사진을 줄이는 Pillow를 받는 중"
#         pictures.load_pillow(install=True)
#     STATE["photo"] = "받은 그대로 (news_backup_photo_px: 0)" if not photo_px else f"가로 {photo_px}px까지 줄여 담음" + (f" ({pictures.PIL_NOTE})" if pictures.PIL_NOTE else "") if pictures.Image else "받은 그대로 — 사진을 줄이는 Pillow가 컨테이너에 없음: " + pictures.PIL_NOTE
#     return photo_px, tried_pillow
