# """기사 보관 응답 처리."""
# import requests

# from news_archive.state import STATE

# UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36", "Accept-Language": "ko-KR,ko;q=0.9"}
# SESSION = requests.Session()
# SESSION.headers.update(UA)


# def fetch(url, referer=None, limit=3_000_000):
#     """한 번 받는다. 돌려주는 것: (내용, 종류, 마지막 주소). 받은 양은 STATE에 더한다"""
#     res = SESSION.get(url, headers={"Referer": referer} if referer else {}, timeout=15, stream=True)
#     try:
#         body = res.raw.read(limit + 1, decode_content=True)
#         STATE["in_mb"] += int(res.headers.get("Content-Length") or len(body)) / 1e6
#         if res.status_code != 200: raise IOError(str(res.status_code))
#         if len(body) > limit: raise IOError("너무 큼")
#         return body, (res.headers.get("Content-Type") or "").split(";")[0].strip().lower(), res.url
#     finally: res.close()
