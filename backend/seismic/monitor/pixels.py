# """강진 관측점별 화소 읽기."""
# import io

# from seismic.monitor.colors import scale

# def read_image(body, lst):
#     from PIL import Image  # 실시간 진도를 쓸 때만
#     im = Image.open(io.BytesIO(body)).convert("RGBA")
#     w, h = im.size
#     px = im.load()
#     out = []
#     for p in lst:
#         x, y = p[6], p[7]
#         if 0 <= x < w and 0 <= y < h:
#             r, g, b, a = px[x, y]
#             out.append(round(scale(r, g, b) * 10 - 3, 2) if a == 255 else None)
#         else:
#             out.append(None)
#     return out
