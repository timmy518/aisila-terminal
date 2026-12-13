"""게시본은 국내 기사 원문과 사진을 수집하지 않는다."""
STATE = {"state": "게시본에서 원문 수집 중지"}


def start(get_items, settings):
    return None


# 백업 구현은 실행하지 않는다.
# """국내 뉴스 백업.

# 터미널이 모으는 뉴스 가운데 국내 기사를 한 건씩 받아, 본문과 대표 사진 한 장을 넣은 HTML 한 파일로 남긴다 (기사가 지워져도 그 파일만으로 글과 사진이 열린다).
#   백업 폴더/2026/2026-10/2026-10-06/2026-10-06 [언론사명] 제목.html   ← 해 / 달 / 날(게시일, 한국 시각) 폴더. 해와 달이 바뀌면 새 폴더가 생긴다
#   백업 폴더/2026/2026-10/2026-10-06/_목록.csv                              ← 그날 처리한 기사 목록 (받지 못한 것도 적는다)
#   백업 폴더/_원문 묶음/2026/2026-10/2026-10-06.tar.xz                      ← 그날 받은 원문 HTML을 한데 묶어 압축한 것 (본문을 잘못 추렸을 때 다시 뽑는 용도)

# 설정 (data/settings.json, 다시 켜지 않아도 바로 반영된다):
#   news_backup          false면 끈다 (기본: 켬)
#   news_backup_dir      백업 폴더 (기본 /news_backup — docker-compose에서 NAS의 백업 폴더를 여기에 이어 준다)
#   news_backup_raw      false면 원문 묶음을 만들지 않는다 (기본: 만든다)
#   news_backup_min_free_gb  남은 공간이 이보다 적으면 멈춘다 (기본 20)
#   news_backup_photo_px 대표 사진을 가로 몇 px까지 줄여 담을지 (기본 1440 — 사용자 지정. 0이면 받은 그대로). 줄이려면 컨테이너에 Pillow가 있어야 한다 (requirements.txt)

# 안전 장치: 백업 폴더에 '_백업 안내.txt'가 있어야만 쓴다 (엉뚱한 폴더가 이어졌을 때 거기에 쌓지 않으려고).
# 받는 속도: 기사마다 한 번, 같은 서버는 3초에 한 번 이하 (한 서버를 같이 쓰는 사이트들은 한데 묶어 센다). 막는 사이트는 30분 쉬고(계속 막으면 두 배씩, 길어도 12시간) 그 기사는 목록에만 남긴다 (우회하지 않는다).
# 이 폴더의 파일은 웹으로 내보내지 않는다 (터미널이 로그인 없이 열려 있다)."""
# import base64
# import csv
# import importlib
# import subprocess
# import sys
# import gzip
# import io
# import json
# import lzma
# import os
# import re
# import shutil
# import socket
# import tarfile
# import threading
# import time
# from urllib.parse import urljoin, urlparse

# import requests
# from bs4 import BeautifulSoup

# # 사진을 줄여 담는 데 Pillow를 쓴다. 컨테이너 이미지에 없으면 이 폴더의 vendor에 받아 둔 것을 쓰고, 그것도 없으면 서버가 한 번 받아 둔다
# # (PyPI의 Pillow 10.4.0, 약 5MB. 이미지를 다시 빌드하지 않아도 재시작만으로 켜지게 하려는 것). 끝내 못 구하면 사진을 받은 그대로 담는다
# Image = ImageOps = None
# PIL_NOTE = ""
# VENDOR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor")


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

# MARKER = "_백업 안내.txt"
# RAW_DIR, INDEX = "_원문 묶음", "_목록.csv"
# INDEX_COLS = ["게시 시각", "언론사", "제목", "원문 주소", "파일", "결과", "크기(KB)", "id"]
# KST = 9 * 3600
# UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36", "Accept-Language": "ko-KR,ko;q=0.9"}
# SESSION = requests.Session()
# SESSION.headers.update(UA)
# STATE = {"state": "시작 전", "dir": "", "queue": 0, "today": "", "saved": 0, "failed": 0, "skipped": 0, "in_mb": 0.0, "out_mb": 0.0, "last": "", "last_at": 0.0, "total_saved": 0, "resting": {}, "error": ""}
# HOST_NEXT, HOST_REST, HOST_FAILS = {}, {}, {}  # 사이트 -> 다음에 받아도 되는 때 / 막혀서 쉬는 끝 시각 / 잇달아 연결에 실패한 횟수
# HOST_BLOCKS = {}  # 사이트 -> 잇달아 막힌 횟수. 막힐 때마다 쉬는 시간을 두 배로 늘린다 (30분, 1시간, 2시간 … 길어도 12시간)
# SERVER_OF = {}  # 사이트 -> (그 사이트가 올라가 있는 서버의 주소, 알아본 때)


# def server_of(host):
#     """받는 간격(3초에 한 번)을 사이트 이름이 아니라 서버를 기준으로 두려고, 사이트가 올라가 있는 서버의 주소(IP)를 알아본다. 못 알아내면 사이트 이름 그대로.
#     여러 언론사가 한 서버를 같이 쓰는 호스팅이 있다: 사이트마다 3초씩 따로 세면 그 서버에는 요청이 몰려, 서버가 우리 쪽 주소를 통째로 막는다 (2026-10-10에 실제로 있었던 일)"""
#     hit = SERVER_OF.get(host)
#     if hit and time.time() - hit[1] < 3600: return hit[0]
#     try: server = sorted({a[4][0] for a in socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)})[0]
#     except Exception: server = host
#     SERVER_OF[host] = (server, time.time())
#     return server


# def day_of(ts): return time.strftime("%Y-%m-%d", time.gmtime(int(ts) + KST))
# def clock_of(ts): return time.strftime("%Y-%m-%d %H:%M", time.gmtime(int(ts) + KST))
# def folder_of(root, ts):
#     """그날의 폴더: 백업 폴더/2026/2026-10/2026-10-06 (사용자 지정)"""
#     t = time.gmtime(int(ts) + KST)
#     return os.path.join(root, time.strftime("%Y", t), time.strftime("%Y-%m", t), time.strftime("%Y-%m-%d", t))


# FULLWIDTH = str.maketrans({'"': "＂", "?": "？", ":": "：", "/": "／", "\\": "＼", "*": "＊", "<": "＜", ">": "＞", "|": "｜", "\r": " ", "\n": " ", "\t": " "})
# def file_name(item):
#     """yyyy-mm-dd [언론사명] 제목 (날짜는 폴더와 같은 꼴). 파일 이름에 못 쓰는 글자는 비슷한 전각 글자로 바꾸고, 너무 길면 자른다 (NAS의 이름 한도는 255바이트)"""
#     name = f"{day_of(item['ts'])} [{str(item['src']).translate(FULLWIDTH).strip()}] {' '.join(str(item['title']).translate(FULLWIDTH).split())}".rstrip(". ")
#     while len(name.encode("utf-8")) > 200: name = name[:-1]
#     return name.rstrip(". ")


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


# # ---------------------------------------------------------------- 본문 추리기

# RE_PROSE = re.compile(r"[다요음임함됨]\.(?=\s|$|[\"'”’)])")
# # 언론사들이 본문에 흔히 쓰는 틀. 새 언론사의 본문이 잘못 잡히면 여기에 그 틀의 이름을 더한다
# BODY_HINTS = ["[itemprop=articleBody]", "#articleBody", "#article-view-content-div", ".article_view", "#news_body_area", ".article-body", "#articeBody", ".news_cnt_detail_wrap", "#dic_area", ".story-news", "#textBody",
#               ".view_con", ".article_txt", "#article_body", ".art_txt", "#contents-article", ".article_body", "#newsContent", ".news_view", "#articleText", ".article-text", ".view_text", "#article_content", ".text_area",
#               ".article-view__body", "#news_content", ".newsct_article", "#article-body", ".article_content", ".view_content", "#CmAdContent", ".news_text", "#articleContent", ".detail_body", "#content_body",
#               ".rns_text", "#textinput", ".tp-article-body", ".article_body_wrap", ".entry-content", ".post-content", ".td-post-content",
#               # 2026-10-10에 더한 언론사들: KBS, 한국일보, 서울경제TV, 브릿지경제, BNT뉴스, 수원일보, VOA 한국어
#               "#cont_newstext", "#article-end-body", "#newsView", ".article_detail_area .news_content", ".body_wrap .content", ".art-main .body", "#article-content .wsw",
#               ".articleBody",  # 서울신문 연예(en.seoul.co.kr)
#               ".news-article"]  # 2026-10-11: TV리포트 (BBC 코리아는 틀 이름이 바뀌는 사이트라 '문장이 많은 덩어리'로 받는다)
# JUNK_LINE = re.compile(r"^(기자|이미지 확대|글자크기|글자 크기|공유하기|공유|프린트|인쇄|스크랩|닫기|확대|축소|가|가\+|가-|URL 복사|URL복사|기사저장|댓글|구독|구독하기|제보하기|\[?사진\]?|관련기사|광고|AD|\|"
#                        r"|기자명|작게|크게|트윗하기|Facebook|Kakao|link|top버튼|ADVERTISEMENT|기사의 본문 내용은 이 글자크기로 변경됩니다\.)$")
# # 본문 틀이 기사 아래의 기자 소개·공유 단추·추천 기사·댓글 칸까지 감싸고 있는 사이트가 많다. 본문 문장이 세 줄 넘게 나온 뒤에 이런 줄을 만나면 거기서 끊는다
# TAIL_CUT = re.compile(r"^(.{0,14}다른\s?기사(\s?더?\s?보기)?(\s?\+)?|기자의 전체기사|SNS 기사보내기|이 기사를 공유합니다|내 댓글 모음|오늘의 추천기사|현재 분류 최신 기사|댓글 운영규정|로그인 후 댓글작성이 가능합니다\."
#                       r"|좋아요|추천해요|응원수|정기후원|후원하기|주요뉴스|함께 보면 좋은 기사|기사는 어떠셨나요\?|많이 본 기사|기사 추천|기사 관련 정보)$")
# JUNK_PART = re.compile(r"무단\s*전재|재배포\s*금지|저작권자|Copyright|All rights reserved|ⓒ|©|카카오톡.*제보|제보는|네이버.*구독|기사제보", re.I)


# def _clean(lines):
#     out, seen = [], set()
#     for line in lines:
#         line = " ".join(str(line).split())
#         if len(line) < 2 or line in seen or JUNK_LINE.match(line) or (len(line) < 90 and JUNK_PART.search(line)): continue
#         seen.add(line); out.append(line)
#     return out


# def _trim_tail(lines):
#     """기사 아래에 붙은 것(기자 소개, 공유 단추, 추천 기사, 댓글 칸)을 끊는다. 끊으면 본문 문장의 절반 넘게 사라지는 자리에서는 끊지 않는다 (기사 중간에 낀 상자일 수 있다)"""
#     prose = [bool(RE_PROSE.search(line)) for line in lines]
#     seen = 0
#     for i, line in enumerate(lines):
#         if seen >= 3 and TAIL_CUT.match(line) and sum(prose[i:]) * 2 <= sum(prose): return lines[:i]
#         seen += prose[i]
#     return lines


# def _described(soup):
#     """기사 설명 자료(JSON-LD)에 든 본문. 없으면 빈 글"""
#     for script in soup.find_all("script", type="application/ld+json"):
#         try: data = json.loads(script.string or "")
#         except Exception: continue
#         stack = [data]
#         while stack:
#             x = stack.pop()
#             if isinstance(x, list): stack += x
#             elif isinstance(x, dict):
#                 if isinstance(x.get("articleBody"), str) and len(x["articleBody"]) > 300: return x["articleBody"]
#                 stack += [v for v in x.values() if isinstance(v, (dict, list))]
#     return ""


# def _fusion(html):
#     """조선일보처럼 본문을 스크립트 자료(Fusion.globalContent)에 넣어 두고 화면에서 그리는 쪽: 그 자료의 글 조각들을 꺼낸다"""
#     at = html.find("Fusion.globalContent=")
#     if at < 0: return []
#     try: data, _ = json.JSONDecoder().raw_decode(html, at + len("Fusion.globalContent="))
#     except ValueError: return []
#     return [BeautifulSoup(str(el.get("content") or ""), "lxml").get_text(" ", strip=True) for el in data.get("content_elements") or [] if isinstance(el, dict) and el.get("type") == "text"]


# def _next_data(soup):
#     """뉴스1처럼 본문을 화면 그리는 자료(__NEXT_DATA__)의 글 조각(contentArrange)으로 넣어 두는 쪽"""
#     node = soup.find("script", id="__NEXT_DATA__")
#     try: parts = json.loads(node.string)["props"]["pageProps"]["articleView"]["contentArrange"]
#     except Exception: return []
#     return [BeautifulSoup(str(el.get("content") or ""), "lxml").get_text(" ", strip=True) for el in parts if isinstance(el, dict) and el.get("type") == "text"]


# def _inner_text(html):
#     """JTBC처럼 본문 글을 화면 그리는 자료의 articleInnerTextContent에 넣어 두는 쪽"""
#     found = re.search(r'"articleInnerTextContent":"((?:[^"\\]|\\.)*)"', html)
#     try: return json.loads('"' + found.group(1) + '"').split("\n") if found else []
#     except ValueError: return []


# RE_UTF8 = re.compile(rb'charset=["\']?utf-?8', re.I)


# def _soup(raw):
#     """페이지가 UTF-8이라고 밝히면 UTF-8로 읽는다. 깨진 글자가 한두 개 섞여 있으면 lxml이 다른 인코딩(windows-1252 등)으로 잘못 짐작해 본문이 비거나 글자가 깨진다 (시사저널·인천일보, 2026-10-11)"""
#     return BeautifulSoup(raw.decode("utf-8", "replace") if RE_UTF8.search(raw[:4000]) else raw, "lxml")


# def body_lines(raw):
#     """본문만 추린다. 돌려주는 것: (줄들, 추린 방법).
#     차례: 문단이 나뉜 기사 설명 자료 → 언론사들이 흔히 쓰는 본문 틀 → 스크립트 자료 안의 본문 → 문단이 안 나뉜 기사 설명 자료 → 문장이 많고 링크가 적은 덩어리"""
#     soup = _soup(raw)
#     described = _described(soup)
#     if "\n" in described.strip(): return _clean(re.split(r"\n+", described)), "기사 설명 자료"
#     fusion = []  # 스크립트 자료 안의 본문 (스크립트를 지우기 전에 꺼내 둔다)
#     if b"Fusion.globalContent=" in raw: fusion = _clean(_fusion(str(soup)))
#     elif b"__NEXT_DATA__" in raw: fusion = _clean(_next_data(soup))
#     elif b"articleInnerTextContent" in raw: fusion = _clean(_inner_text(raw.decode("utf-8", "replace")))
#     inside = {id(up) for sel in BODY_HINTS for node in soup.select(sel) if len(node.get_text(strip=True)) >= 200 for up in node.parents}
#     for tag in soup(["script", "style", "noscript", "iframe", "nav", "footer", "header", "aside", "svg", "button", "figure", "select"]):
#         if tag.name == "header" and id(tag) in inside: continue  # 기사 전체가 header 안에 들어 있는 사이트 (주간한국): 본문 틀을 감싼 header는 지우지 않는다
#         tag.decompose()
#     found = [(len(node.get_text(strip=True)), sel, node) for sel in BODY_HINTS for node in soup.select(sel)]
#     if found:  # 본문 틀이 있으면 그것을 믿는다
#         size, sel, best = max(found, key=lambda x: x[0])
#         if size >= 40: return _trim_tail(_clean(best.get_text("\n", strip=True).split("\n"))), "본문 틀 " + sel
#     if fusion: return fusion, "스크립트 자료"
#     if described: return _clean(re.split(r"(?<=[다요]\.)\s{2,}", described)), "기사 설명 자료 (한 덩어리)"
#     if found: return [], "본문 없음"  # 본문 틀은 있는데 글이 거의 없다: 제목만 올라온 기사 (다른 덩어리를 본문으로 잘못 잡지 않는다)
#     best, score = None, 0
#     for node in soup.find_all(["article", "div", "section", "td"]):  # 문장으로 끝나는 줄(…다. …요.)이 많고 링크 글자가 적은 덩어리. 제목 목록 같은 것은 문장이 없어 걸러진다
#         text = node.get_text(" ", strip=True)
#         prose = len(RE_PROSE.findall(text))
#         s = prose * 60 + len(text) - 3 * sum(len(a.get_text(strip=True)) for a in node.find_all("a"))
#         if prose >= 3 and 200 < len(text) < 20000 and s > score: best, score = node, s
#     if best is None: return [], "본문 없음"
#     return _trim_tail(_clean(best.get_text("\n", strip=True).split("\n"))), "문장이 많은 덩어리"


# def esc(text): return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


# PAGE = """<!DOCTYPE html>
# <html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
# <title>__TITLE__</title>
# <style>
# body { margin: 0; background: #f6f5f1; color: #1c1c1c; font: 17px/1.85 "Malgun Gothic", "Apple SD Gothic Neo", sans-serif; }
# main { max-width: 720px; margin: 0 auto; padding: 36px 20px 60px; background: #fff; min-height: 100vh; box-sizing: border-box; }
# .meta { color: #666; font-size: 14px; } .meta b { color: #b3541e; font-weight: 600; }
# h1 { font-size: 28px; line-height: 1.4; margin: 6px 0 22px; }
# img { display: block; max-width: 100%; height: auto; margin: 0 0 24px; }
# p { margin: 0 0 1.05em; word-break: keep-all; overflow-wrap: anywhere; }
# footer { margin-top: 40px; padding-top: 14px; border-top: 1px solid #ddd; color: #777; font-size: 13px; line-height: 1.7; overflow-wrap: anywhere; } .note { color: #999; font-size: 13px; }
# </style></head><body><main>
# <div class="meta"><b>__SRC__</b> · __WHEN__</div>
# <h1>__TITLE__</h1>
# __PHOTO__
# __BODY__
# <footer>원문: <a href="__LINK__">__LINK__</a><br>저장: __SAVED__ · 본문 추린 방법: __HOW__</footer>
# </main></body></html>"""


# def image_uri(body, kind):
#     if not kind.startswith("image/"):
#         kind = "image/png" if body[:4] == b"\x89PNG" else "image/gif" if body[:3] == b"GIF" else "image/webp" if body[8:12] == b"WEBP" else "image/jpeg"
#     return "data:" + kind + ";base64," + base64.b64encode(body).decode()


# def shrink(body, kind, max_w):
#     """사진을 가로 max_w까지 줄여 다시 담는다. 돌려주는 것: (내용, 종류). 움직이는 그림은 그대로 두고, 줄여도 4분의 1 이상 작아지지 않거나 읽지 못하면 받은 것을 그대로 쓴다.
#     색이 적은 그림(도표·글자 그림)은 PNG로 두어 글자가 뭉개지지 않게 하고, 사진은 JPEG(품질 82)로 담는다"""
#     if not Image or not max_w: return body, kind
#     try:
#         im = Image.open(io.BytesIO(body))
#         if getattr(im, "is_animated", False): return body, kind
#         im = ImageOps.exif_transpose(im)  # 휴대폰 사진의 돌려 찍은 방향을 반영한다
#         if im.width > max_w: im = im.resize((max_w, max(1, round(im.height * max_w / im.width))), Image.Resampling.LANCZOS)
#         flat, buf = im.convert("RGBA"), io.BytesIO()
#         if flat.getcolors(maxcolors=2048) is not None:  # 색이 2048가지 이하: 도표·글자 그림
#             flat.quantize(colors=256, method=Image.Quantize.FASTOCTREE).save(buf, "PNG", optimize=True)
#             new_kind = "image/png"
#         else:
#             white = Image.new("RGB", flat.size, (255, 255, 255))
#             white.paste(flat, mask=flat.split()[3])  # 투명한 곳은 흰 바탕
#             white.save(buf, "JPEG", quality=82, optimize=True, progressive=True)
#             new_kind = "image/jpeg"
#         return (buf.getvalue(), new_kind) if len(buf.getvalue()) < len(body) * 0.75 else (body, kind)  # 4분의 1 이상 작아질 때만 바꾼다 (이미 작게 저장된 사진을 괜히 다시 압축하지 않는다)
#     except Exception: return body, kind


# def make_page(item, raw, final_url, photo_px=1440):
#     """본문과 대표 사진 한 장을 넣은 HTML 한 파일. 돌려주는 것: (내용, 본문 줄 수, 추린 방법)"""
#     soup = _soup(raw)
#     og, photo = soup.find("meta", property="og:image"), ""
#     if og and og.get("content"):
#         try:
#             body, kind, _ = fetch(urljoin(final_url, og["content"].strip()), final_url, 12_000_000 if Image and photo_px else 4_000_000)  # 줄여 담을 수 있으면 큰 원본도 받는다
#             small, kind = shrink(body, kind, photo_px)
#             mark = ' data-reduced="' + str(photo_px) + '"' if len(small) < len(body) else ""  # 줄여 담은 사진이라는 표시 (다시 줄이지 않게)
#             if len(small) > 500: photo = '<img src="' + image_uri(small, kind) + '" alt=""' + mark + '>'
#         except Exception as e: photo = "<p class=note>대표 사진을 받지 못했습니다 (" + esc(e) + ")</p>"
#     lines, how = body_lines(raw)
#     body_html = "".join("<p>" + esc(line) + "</p>" for line in lines) or "<p class=note>본문 없이 제목만 올라온 기사입니다 (속보 등).</p>"
#     fill = {"__TITLE__": esc(item["title"]), "__SRC__": esc(item["src"]), "__WHEN__": clock_of(item["ts"]), "__PHOTO__": photo, "__BODY__": body_html, "__LINK__": esc(final_url),
#             "__SAVED__": clock_of(time.time()), "__HOW__": esc(how)}
#     return re.sub("__[A-Z]+__", lambda m: fill[m.group(0)], PAGE).encode("utf-8"), len(lines), how


# # ---------------------------------------------------------------- 저장

# def index_rows(folder):
#     try:
#         with open(os.path.join(folder, INDEX), "r", encoding="utf-8-sig", newline="") as f: return list(csv.DictReader(f))
#     except (OSError, csv.Error): return []


# def index_add(folder, row):
#     path = os.path.join(folder, INDEX)
#     fresh = not os.path.exists(path)
#     with open(path, "a", encoding="utf-8-sig", newline="") as f:  # 엑셀에서 바로 열리게 BOM을 붙인다
#         writer = csv.writer(f)
#         if fresh: writer.writerow(INDEX_COLS)
#         writer.writerow(row)


# def real_link(link):
#     """구글 뉴스의 중계 주소 가운데 원래 주소가 그대로 들어 있는 것은 풀어 준다. 못 풀면 None"""
#     if "news.google.com" not in link: return link
#     try:
#         code = link.split("/articles/")[1].split("?")[0]
#         blob = base64.urlsafe_b64decode(code + "=" * (-len(code) % 4))
#         found = re.search(rb"https?://[^\x00-\x20\x7f-\xff\"]+", blob)
#         return found.group(0).decode() if found else None
#     except Exception: return None


# def save_item(root, item, keep_raw, photo_px=1440):
#     """기사 하나를 받아 저장한다. 돌려주는 것: 결과 글. 목록에도 한 줄 적는다"""
#     folder = folder_of(root, item["ts"])
#     os.makedirs(folder, exist_ok=True)
#     link, name, result, size = real_link(item["link"]), "", "", 0
#     host = urlparse(link or item["link"]).netloc
#     try:
#         if not link: result = "중계 주소라 원문을 받지 못함"
#         else:
#             raw, kind, final = fetch(link)
#             HOST_FAILS.pop(host, None); HOST_BLOCKS.pop(host, None)
#             if "html" not in kind and b"<html" not in raw[:2000].lower(): raise IOError("HTML이 아님")
#             page, n_lines, how = make_page(item, raw, final, photo_px)
#             name = file_name(item)
#             path = os.path.join(folder, name + ".html")
#             if os.path.exists(path): name += " (" + str(item["id"])[:6] + ")"; path = os.path.join(folder, name + ".html")  # 같은 날 같은 언론사의 같은 제목
#             with open(path, "wb") as f: f.write(page)
#             size = len(page)
#             STATE["out_mb"] += size / 1e6
#             if keep_raw:
#                 stage = os.path.join(root, RAW_DIR, "임시", time.strftime("%Y-%m-%d", time.gmtime(int(item["ts"]) + KST)))
#                 os.makedirs(stage, exist_ok=True)
#                 with gzip.open(os.path.join(stage, re.sub(r"[^0-9A-Za-z가-힣]+", "_", str(item["src"])) + "__" + str(item["id"]) + ".html.gz"), "wb") as f: f.write(raw)
#             result = "저장" if n_lines else "저장 (본문 없이 제목만)"
#             STATE["saved"] += 1; STATE["total_saved"] += 1
#             STATE["last"], STATE["last_at"] = name[:80], time.time()
#     except Exception as e:
#         refused = isinstance(e, (requests.ConnectionError, requests.Timeout)) or str(e)[:1] == "5"
#         if refused: HOST_FAILS[host] = HOST_FAILS.get(host, 0) + 1
#         if str(e) in ("403", "429", "401") or (refused and HOST_FAILS[host] >= 4):  # 막거나 연결을 계속 받아 주지 않는 사이트는 30분 쉰다. 쉬고 나서도 또 막히면 두 배씩 더 쉰다
#             HOST_BLOCKS[host] = HOST_BLOCKS.get(host, 0) + 1
#             HOST_REST[host] = time.time() + min(1800 * 2 ** (HOST_BLOCKS[host] - 1), 12 * 3600)
#         if refused and item.get("_tries", 0) < 2:  # 잠깐의 연결 문제일 수 있다: 목록에 적지 않고 10분 뒤에 다시
#             item["_tries"], item["_after"] = item.get("_tries", 0) + 1, time.time() + 600
#             return None
#         result = "받지 못함: " + (type(e).__name__ if not isinstance(e, IOError) or not str(e) else str(e))[:60]
#         STATE["failed"] += 1
#     if not name and not result.startswith("받지"): STATE["skipped"] += 1
#     index_add(folder, [clock_of(item["ts"]), item["src"], item["title"], link or item["link"], name + ".html" if name else "", result, size // 1024, item["id"]])
#     return result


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


# # ---------------------------------------------------------------- 돌리기

# def run(get_items, settings):
#     seen, queue, packed_day, today, tried_pillow = {}, [], "", "", False
#     while True:
#         try:
#             conf = settings() or {}
#             root = str(conf.get("news_backup_dir") or "/news_backup")
#             STATE["dir"] = root
#             if conf.get("news_backup") is False: STATE["state"] = "꺼 둠 (news_backup: false)"; time.sleep(30); continue
#             if not os.path.isdir(root): STATE["state"] = "백업 폴더가 이어져 있지 않음 (docker-compose의 볼륨)"; time.sleep(60); continue
#             if not os.path.exists(os.path.join(root, MARKER)): STATE["state"] = f"이 폴더에 '{MARKER}'가 없어 쓰지 않음 (엉뚱한 폴더가 이어진 것일 수 있음)"; time.sleep(60); continue
#             free = shutil.disk_usage(root).free / 1e9
#             STATE["free_gb"] = round(free)
#             if free < float(conf.get("news_backup_min_free_gb") or 20): STATE["state"] = f"남은 공간 {free:.0f}GB — 멈춤"; time.sleep(120); continue
#             now = time.time()
#             day = day_of(now)
#             if day != today:  # 날이 바뀌면 그날의 셈을 새로 한다
#                 today = STATE["today"] = day
#                 STATE.update({"saved": 0, "failed": 0, "skipped": 0, "in_mb": 0.0, "out_mb": 0.0})
#                 for old in [k for k, at in seen.items() if now - at > 3 * 86400]: del seen[old]
#             if not seen:  # 다시 켜졌을 때: 어제와 오늘의 목록에 있는 것은 다시 받지 않는다
#                 for back in (0, 1):
#                     for row in index_rows(folder_of(root, now - back * 86400)): seen[row.get("id")] = now
#                 STATE["saved"] = sum(1 for row in index_rows(folder_of(root, now)) if str(row.get("결과", "")).startswith("저장"))
#             for item in get_items() or []:
#                 if item.get("lang") != "ko" or item["id"] in seen: continue
#                 seen[item["id"]] = now
#                 queue.append(item)
#             if len(queue) > 4000: del queue[:len(queue) - 4000]  # 너무 밀리면 오래된 것부터 버린다
#             keep_raw, until = conf.get("news_backup_raw") is not False, now + 20
#             try: photo_px = max(0, int(conf.get("news_backup_photo_px", 1440)))
#             except (TypeError, ValueError): photo_px = 1440
#             if photo_px and not Image and not tried_pillow:  # 사진을 줄이려는데 Pillow가 없다: 한 번만 받아 본다
#                 tried_pillow = True
#                 STATE["photo"] = "사진을 줄이는 Pillow를 받는 중"
#                 load_pillow(install=True)
#             STATE["photo"] = "받은 그대로 (news_backup_photo_px: 0)" if not photo_px else f"가로 {photo_px}px까지 줄여 담음" + (f" ({PIL_NOTE})" if PIL_NOTE else "") if Image else "받은 그대로 — 사진을 줄이는 Pillow가 컨테이너에 없음: " + PIL_NOTE
#             STATE["state"], STATE["error"] = "받는 중" if queue else "새 기사를 기다리는 중", ""
#             while queue and time.time() < until:  # 20초 동안: 지금 받아도 되는 사이트의 기사를 앞에서부터
#                 t = time.time()
#                 pick = next((i for i, it in enumerate(queue[:300]) if it.get("_after", 0) <= t and HOST_NEXT.get(server_of(urlparse(it["link"]).netloc), 0) <= t), None)
#                 if pick is None: time.sleep(0.5); continue
#                 item = queue.pop(pick)
#                 host = urlparse(item["link"]).netloc
#                 if HOST_REST.get(host, 0) > t:  # 쉬는 중인 사이트의 기사는 받지 않고 목록에만 적는다
#                     folder = folder_of(root, item["ts"])
#                     os.makedirs(folder, exist_ok=True)
#                     index_add(folder, [clock_of(item["ts"]), item["src"], item["title"], item["link"], "", "사이트가 받아 주지 않아 건너뜀", 0, item["id"]])
#                     STATE["skipped"] += 1
#                     continue
#                 HOST_NEXT[server_of(host)] = t + 3
#                 if save_item(root, item, keep_raw, photo_px) is None: queue.append(item)  # 다시 해 볼 것
#             STATE["queue"] = len(queue)
#             STATE["resting"] = {h: round((at - time.time()) / 60) for h, at in HOST_REST.items() if at > time.time()}
#             if keep_raw and packed_day != day and time.gmtime(now + KST).tm_hour >= 1 and not queue:  # 새벽 1시 뒤, 밀린 것이 없을 때 어제 치를 묶는다
#                 packed_day = day
#                 pack_raw(root)
#         except Exception as e:
#             STATE["error"] = f"{type(e).__name__}: {str(e)[:120]}"
#             print(f"[news_backup] 실패: {STATE['error']}")
#             time.sleep(30)
#         time.sleep(5 if queue else 20)


# def start(get_items, settings):
#     threading.Thread(target=run, args=(get_items, settings), daemon=True).start()
