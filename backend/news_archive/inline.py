# """기사 첨부 자료 인코딩."""
# import base64

# def image_uri(body, kind):
#     if not kind.startswith("image/"):
#         kind = "image/png" if body[:4] == b"\x89PNG" else "image/gif" if body[:3] == b"GIF" else "image/webp" if body[8:12] == b"WEBP" else "image/jpeg"
#     return "data:" + kind + ";base64," + base64.b64encode(body).decode()
