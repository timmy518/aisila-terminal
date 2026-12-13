# """기사 첨부 크기 조정."""
# import io

# from news_archive import pictures

# def shrink(body, kind, max_w):
#     """사진을 가로 max_w까지 줄여 다시 담는다. 돌려주는 것: (내용, 종류). 움직이는 그림은 그대로 두고, 줄여도 4분의 1 이상 작아지지 않거나 읽지 못하면 받은 것을 그대로 쓴다.
#     색이 적은 그림(도표·글자 그림)은 PNG로 두어 글자가 뭉개지지 않게 하고, 사진은 JPEG(품질 82)로 담는다"""
#     if not pictures.Image or not max_w: return body, kind
#     try:
#         im = pictures.Image.open(io.BytesIO(body))
#         if getattr(im, "is_animated", False): return body, kind
#         im = pictures.ImageOps.exif_transpose(im)  # 휴대폰 사진의 돌려 찍은 방향을 반영한다
#         if im.width > max_w: im = im.resize((max_w, max(1, round(im.height * max_w / im.width))), pictures.Image.Resampling.LANCZOS)
#         flat, buf = im.convert("RGBA"), io.BytesIO()
#         if flat.getcolors(maxcolors=2048) is not None:  # 색이 2048가지 이하: 도표·글자 그림
#             flat.quantize(colors=256, method=pictures.Image.Quantize.FASTOCTREE).save(buf, "PNG", optimize=True)
#             new_kind = "image/png"
#         else:
#             white = pictures.Image.new("RGB", flat.size, (255, 255, 255))
#             white.paste(flat, mask=flat.split()[3])  # 투명한 곳은 흰 바탕
#             white.save(buf, "JPEG", quality=82, optimize=True, progressive=True)
#             new_kind = "image/jpeg"
#         return (buf.getvalue(), new_kind) if len(buf.getvalue()) < len(body) * 0.75 else (body, kind)  # 4분의 1 이상 작아질 때만 바꾼다 (이미 작게 저장된 사진을 괜히 다시 압축하지 않는다)
#     except Exception: return body, kind
