"""일본 기상청 지진 발표. 공개 배포본에서는 강진 모니터 중계·영상 분석·속보를 사용하지 않는다."""
# 강진 모니터 의존 코드 (KyoshinMonitorLib 색상식, MIT, Copyright (c) 2020 ingen084)
# import colorsys, io, json, math, os, threading
# from collections import deque
# from datetime import timedelta, timezone
# from fastapi import HTTPException
# from fastapi.responses import Response
import re
import time
from datetime import datetime

import requests
from fastapi import APIRouter

router = APIRouter(prefix="/jp/quake")
# KMONI = "http://www.kmoni.bosai.go.jp"
# JST = timezone(timedelta(hours=9))
# HTTP = requests.Session()
# HTTP.headers.update({"User-Agent": "Mozilla/5.0 (AISiLa Terminal; personal viewer)"})
# IMG = {"rt": "/data/map_img/RealTimeImg/jma_s/{d}/{t}.jma_s.gif", "ps": "/data/map_img/PSWaveImg/eew/{d}/{t}.eew.gif", "est": "/data/map_img/EstShindoImg/eew/{d}/{t}.eew.gif"}
# STATIC = {"base": "/data/map_img/CommonImg/base_map_w.gif", "scale": "/data/map_img/ScaleImg/nied_jma_s_w_scale.gif"}
# SYNC_EVERY, LAG = 15, 1  # 초. 강진 모니터 시각을 다시 맞추는 간격 · 그림이 올라오기를 기다리는 몫
# GAP = 0.12  # 초. 강진 모니터로 나가는 요청 사이의 최소 간격 (여러 화면이 열려 있어도 한 줄로)
# CLOCK = {"offset": None, "at": 0.0, "error": ""}  # offset = 강진 모니터 시각 - 이 서버 시각 (초)
# LOCK, LINE, SLOCK = threading.Lock(), threading.Lock(), threading.Lock()
# LAST = {"at": 0.0}
# EEW, PICS, KEEP = {}, {}, {}  # t -> 속보 · (종류, t) -> 그림 · 이름 -> 바탕 그림
# EEW_FIELDS = ("report_time", "origin_time", "region_code", "region_name", "latitude", "longitude", "depth", "magunitude", "calcintensity",
#               "report_num", "report_id", "is_final", "is_cancel", "is_training", "alertflg")
# RE_T = re.compile(r"^\d{14}$")

# # ---- 실시간 진도 (2026-10-26)
# POINTS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "atlas_data", "jp_quake", "points.json")
# NEAR_KM, RISE, FLOOR, MIN_PTS, EVENT_HOLD = 60.0, 1.0, -0.5, 3, 60  # 흔들림 감지 규칙 (머리말)
# APART_KM = 300.0  # 이어 보는 동안이라도 가장 센 곳이 처음 잡힌 곳에서 이만큼 넘게 떨어지면 다른 흔들림으로 본다
# SHOW_FROM = 0.5  # 실시간 진도 이 값(진도 1에 해당) 이상인 관측점만 화면으로 보낸다 — 흔들리는 관측점은 값이 낮아도 보낸다
# PTS = {"list": None, "near": None, "error": "", "about": None}
# HIST = deque(maxlen=12)  # (t, [관측점마다 실시간 진도 | None]) — 이어지는 초만
# SHAKE = {}  # t -> 결과
# EVENT = {"cur": None}


# def get(path, timeout=6):
#     """강진 모니터에 한 줄로 (요청 사이 GAP초). 실패하면 RuntimeError (주소는 싣지 않는다)"""
#     with LINE:
#         wait = LAST["at"] + GAP - time.time()
#         if wait > 0: time.sleep(wait)
#         try: res = HTTP.get(KMONI + path, timeout=timeout)
#         except Exception as e: raise RuntimeError(f"강진 모니터에 닿지 못했습니다 ({type(e).__name__})") from None
#         finally: LAST["at"] = time.time()
#     return res


# def stamp(dt): return dt.strftime("%Y%m%d%H%M%S")
# def parse(t): return datetime.strptime(t, "%Y%m%d%H%M%S").replace(tzinfo=JST)


# def now_t():
#     """강진 모니터의 지금 시각 (그림이 올라와 있을 만한 것). 15초마다 latest.json으로 맞춘다"""
#     with LOCK:
#         if CLOCK["offset"] is None or time.time() - CLOCK["at"] > SYNC_EVERY:
#             try:
#                 body = get("/webservice/server/pros/latest.json").json()
#                 latest = datetime.strptime(body["latest_time"], "%Y/%m/%d %H:%M:%S").replace(tzinfo=JST)
#                 CLOCK.update(offset=latest.timestamp() - time.time(), at=time.time(), error="")
#             except Exception as e:
#                 CLOCK["error"] = str(e)[:120] if isinstance(e, RuntimeError) else f"강진 모니터 시각을 읽지 못했습니다 ({type(e).__name__})"
#                 if CLOCK["offset"] is None: raise RuntimeError(CLOCK["error"]) from None
#                 CLOCK["at"] = time.time() - SYNC_EVERY + 5  # 5초 뒤 다시
#         return stamp(datetime.fromtimestamp(int(time.time() + CLOCK["offset"]) - LAG, JST))


# def eew_at(t):
#     """그 초의 긴급지진속보 (없으면 None). 같은 초는 한 번만 받는다"""
#     if t in EEW: return EEW[t]
#     body = get(f"/webservice/hypo/eew/{t}.json").json()
#     out = None
#     if (body.get("result") or {}).get("status") == "success" and body.get("report_time"):
#         out = {k: str(body.get(k) or "") for k in EEW_FIELDS}
#     if len(EEW) > 300: EEW.clear()
#     EEW[t] = out
#     return out


# def picture(kind, t):
#     """그 초의 그림 (없으면 None). 같은 초는 한 번만 받는다. 닿지 못하면 RuntimeError"""
#     key = (kind, t)
#     body = PICS.get(key)
#     if body is None:
#         res = get(IMG[kind].format(d=t[:8], t=t))
#         if res.status_code != 200 or not res.content.startswith(b"GIF"): return None
#         body = res.content
#         if len(PICS) > 240:
#             for old in sorted(PICS, key=lambda k: k[1])[:120]: del PICS[old]
#         PICS[key] = body
#     return body


# # ---------------------------------------------------------------- 실시간 진도 (그림의 색 → 관측점마다의 값)
# def km(a, b):  # (위도, 경도) 둘 사이 거리 km (가까운 거리용 어림)
#     k = math.cos(math.radians((a[0] + b[0]) / 2))
#     return math.hypot((a[0] - b[0]) * 111.32, (a[1] - b[1]) * 111.32 * k)


# def points():
#     """관측점 목록과 NEAR_KM 안 이웃 (처음 한 번 읽는다)"""
#     if PTS["list"] is None and not PTS["error"]:
#         try:
#             d = json.load(open(POINTS_FILE, encoding="utf-8"))
#             lst = d["points"]  # [코드, 이름, 현 번호, 지역, 위도, 경도, x, y]
#             cell = {}
#             for i, p in enumerate(lst): cell.setdefault((int(p[4] / 0.6), int(p[5] / 0.6)), []).append(i)
#             near = []
#             for i, p in enumerate(lst):
#                 gy, gx = int(p[4] / 0.6), int(p[5] / 0.6)
#                 near.append([j for dy in (-1, 0, 1) for dx in (-1, 0, 1) for j in cell.get((gy + dy, gx + dx), ())
#                              if j != i and km((p[4], p[5]), (lst[j][4], lst[j][5])) <= NEAR_KM])
#             PTS.update(list=lst, near=near, about=d.get("source", ""))
#         except Exception as e:
#             PTS["error"] = f"관측점 목록을 읽지 못했습니다 ({type(e).__name__})"
#     return PTS["list"]


# def scale(r, g, b):
#     """색 → 0~1 눈금 (KyoshinMonitorLib ColorConverter.ConvertToScaleAtPolynomialInterpolation 과 같은 식). 실시간 진도 = 눈금 × 10 − 3"""
#     h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
#     if v <= 0.1 or s <= 0.75: return 0.0
#     if h > 0.1476: x = ((((((280.31 * h - 916.05) * h + 1142.6) * h - 709.95) * h + 234.65) * h - 40.27) * h) + 3.2217
#     elif h > 0.001: x = ((((151.4 * h - 49.32) * h + 6.753) * h - 2.481) * h) + 0.9033
#     else: x = ((-0.005171 * v - 0.3282) * v) + 1.2236
#     return max(0.0, x)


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


# def detect(t, vals):
#     """흔들리는 관측점과 흔들림 감지 (머리말의 규칙). → (흔들림 | None, 흔들리는 관측점 번호들)"""
#     lst, near = PTS["list"], PTS["near"]
#     frames = [f[1] for f in HIST]
#     active = []
#     if len(frames) >= 6:
#         base = frames[:-3][-7:]  # 4~10초 전
#         for i, v in enumerate(vals):
#             if v is None or v < FLOOR: continue
#             old = [f[i] for f in base if f[i] is not None]
#             if len(old) >= 3 and v - min(old) >= RISE: active.append(i)
#     on, seen, best = set(active), set(), None
#     for i in active:  # 이어진 무리 (NEAR_KM 안에서 이어짐)
#         if i in seen: continue
#         group, todo = [], [i]
#         seen.add(i)
#         while todo:
#             j = todo.pop(); group.append(j)
#             for k in near[j]:
#                 if k in on and k not in seen: seen.add(k); todo.append(k)
#         if len(group) >= MIN_PTS and (best is None or (len(group), max(vals[j] for j in group)) > (len(best), max(vals[j] for j in best))): best = group
#     now, cur = parse(t), EVENT["cur"]
#     if best:
#         top = sorted(best, key=lambda j: -vals[j])
#         lats, lons = [lst[j][4] for j in best], [lst[j][5] for j in best]
#         box = [min(lons), min(lats), max(lons), max(lats)]
#         level = vals[top[0]]
#         far = cur is not None and km((lst[top[0]][4], lst[top[0]][5]), (cur["first"][1], cur["first"][0])) > APART_KM  # 멀리 떨어진 곳의 흔들림은 따로
#         if cur is None or far or (now - parse(cur["last"])).total_seconds() > EVENT_HOLD:
#             cur = {"id": t, "start": t, "last": t, "level": level, "bbox": box, "first": [lst[top[0]][5], lst[top[0]][4]], "n": len(best)}
#         else:
#             ob = cur["bbox"]
#             cur.update(last=t, level=max(cur["level"], level), n=max(cur["n"], len(best)), bbox=[min(ob[0], box[0]), min(ob[1], box[1]), max(ob[2], box[2]), max(ob[3], box[3])])
#         cur["top"] = [[j, vals[j]] for j in top[:6]]
#         cur["now"] = level
#         EVENT["cur"] = cur
#     if cur:
#         quiet = (now - parse(cur["last"])).total_seconds()
#         if quiet > EVENT_HOLD * 3:
#             EVENT["cur"] = cur = None
#         else:
#             cur["active"] = quiet <= 5
#             if not best: cur["top"], cur["now"] = [], None
#     return (dict(cur) if cur else None), active


# def shake_at(t):
#     """그 초의 실시간 진도 요약 (그림이 아직 없으면 None). 같은 초는 한 번만 셈한다"""
#     with SLOCK:
#         if t in SHAKE: return SHAKE[t]
#         lst = points()
#         if not lst: return None
#         body = picture("rt", t)
#         if body is None: return None
#         vals = read_image(body, lst)
#         if HIST and t <= HIST[-1][0]:
#             ev, active = (dict(EVENT["cur"]) if EVENT["cur"] else None), []  # 늦게 온 초: 이력에 넣지 않는다
#         else:
#             if HIST and (parse(t) - parse(HIST[-1][0])).total_seconds() > 3: HIST.clear()  # 이어지지 않으면 처음부터
#             ev, active = detect(t, vals)
#             HIST.append((t, vals))
#         ok = [(v, i) for i, v in enumerate(vals) if v is not None]
#         top = max(ok) if ok else None
#         act = set(active)
#         res = {"t": t, "max": [top[1], top[0]] if top else None, "n1": sum(1 for v, _ in ok if v >= 0.5), "n": len(ok),
#                "pts": [[i, v] for v, i in ok if v >= SHOW_FROM or i in act], "rising": sorted(act), "event": ev}
#         if len(SHAKE) > 30:
#             for old in sorted(SHAKE)[:15]: del SHAKE[old]
#         SHAKE[t] = res
#         return res


# @router.get("/now")
# def quake_now(shake: int = 0):
#     try:
#         t = now_t()
#         eew = eew_at(t)
#     except RuntimeError as e: raise HTTPException(status_code=502, detail=str(e))
#     except ValueError: raise HTTPException(status_code=502, detail="강진 모니터의 답을 읽지 못했습니다")
#     out = {"t": t, "eew": eew, "sync_error": CLOCK["error"]}
#     if shake:
#         out["shake"], out["shake_error"] = None, PTS["error"]
#         try:
#             for cand in (t, stamp(parse(t) - timedelta(seconds=1))):  # 그 초의 그림이 아직 없으면 1초 앞의 것
#                 res = shake_at(cand)
#                 if res: out["shake"] = res; break
#         except RuntimeError as e: out["shake_error"] = str(e)
#         except Exception as e: out["shake_error"] = f"실시간 진도를 읽지 못했습니다 ({type(e).__name__})"
#     return out


# @router.get("/points")
# def quake_points():
#     lst = points()
#     if not lst: raise HTTPException(status_code=503, detail=PTS["error"] or "관측점 목록이 없습니다")
#     return {"source": PTS["about"], "points": [[p[0], p[1], p[2], p[3], p[4], p[5]] for p in lst]}


# @router.get("/img/{kind}/{t}")
# def quake_img(kind: str, t: str):
#     if kind not in IMG or not RE_T.match(t): raise HTTPException(status_code=404)
#     try: age = time.time() - parse(t).timestamp()
#     except ValueError: raise HTTPException(status_code=404)
#     if not -120 < age < 1800: raise HTTPException(status_code=404, detail="지금에서 30분 안의 그림만 줍니다")
#     try: body = picture(kind, t)
#     except RuntimeError as e: raise HTTPException(status_code=502, detail=str(e))
#     if body is None: raise HTTPException(status_code=404, detail="아직 그 그림이 없습니다")
#     return Response(body, media_type="image/gif", headers={"Cache-Control": "private, max-age=900"})


# @router.get("/static/{name}")
# def quake_static(name: str):
#     if name not in STATIC: raise HTTPException(status_code=404)
#     if name not in KEEP:
#         try: res = get(STATIC[name], timeout=15)
#         except RuntimeError as e: raise HTTPException(status_code=502, detail=str(e))
#         if res.status_code != 200 or not res.content.startswith(b"GIF"): raise HTTPException(status_code=502, detail="강진 모니터의 바탕 그림을 받지 못했습니다")
#         KEEP[name] = res.content
#     return Response(KEEP[name], media_type="image/gif", headers={"Cache-Control": "private, max-age=86400"})


# def status():
#     ev = EVENT["cur"]
#     return {"synced": CLOCK["offset"] is not None, "offset_s": round(CLOCK["offset"], 1) if CLOCK["offset"] is not None else None,
#             "synced_ago_s": round(time.time() - CLOCK["at"]) if CLOCK["at"] else None, "error": CLOCK["error"], "pictures": len(PICS),
#             "points": len(PTS["list"] or []), "points_error": PTS["error"], "shake_last": max(SHAKE) if SHAKE else None,
#             "event": {k: ev[k] for k in ("id", "last", "level", "n") if k in ev} if ev else None}


# @router.get("/status")
# def get_status(): return status()


# # ---------------------------------------------------------------- 관제 탭 일본 레이어 '지진' 묶음 (2026-10-26 사용자 "레이어로도 되게끔 기능을 복사")
# # 지진 창과 같은 값을 레이어 목록의 레이어로도 낸다 — atlas.py 의 LIVE 에 붙는다 (live/jp_shake · live/jp_eew · live/jp_jma). 지진 창은 그대로 둔다.
PREF_KO = ["", "홋카이도", "아오모리", "이와테", "미야기", "아키타", "야마가타", "후쿠시마", "이바라키", "도치기", "군마", "사이타마", "지바", "도쿄", "가나가와", "니가타", "도야마",
           "이시카와", "후쿠이", "야마나시", "나가노", "기후", "시즈오카", "아이치", "미에", "시가", "교토", "오사카", "효고", "나라", "와카야마", "돗토리", "시마네",
           "오카야마", "히로시마", "야마구치", "도쿠시마", "가가와", "에히메", "고치", "후쿠오카", "사가", "나가사키", "구마모토", "오이타", "미야자키", "가고시마", "오키나와"]
# VP, VS = 6.0, 3.5  # km/초. P파·S파 원의 어림 속도 (지진 창과 같다)
JMA_LIST = "https://www.jma.go.jp/bosai/quake/data/list.json"
JMA = {"at": 0.0, "rows": None, "error": ""}
SHINDO_KO = {"1": "1", "2": "2", "3": "3", "4": "4", "5-": "5약", "5+": "5강", "6-": "6약", "6+": "6강", "7": "7"}


# def rt_class(v):
#     """실시간 진도 → 진도 계급 (지진 창의 rtClass 와 같다)"""
#     return "0" if v < 0.5 else "1" if v < 1.5 else "2" if v < 2.5 else "3" if v < 3.5 else "4" if v < 4.5 else "5약" if v < 5.0 else "5강" if v < 5.5 else "6약" if v < 6.0 else "6강" if v < 6.5 else "7"


# def layer_shake(q):
#     """레이어 '실시간 진도' — 진도 1 이상(실시간 진도 0.5 이상)과 오르는 중인 관측점"""
#     cols = ["lon", "lat", "v", "shindo", "name", "pref", "code", "rising"]
#     try:
#         t = now_t()
#         res = shake_at(t) or shake_at(stamp(parse(t) - timedelta(seconds=1)))
#     except RuntimeError as e:
#         return {"cols": cols, "rows": [], "every": 5, "error": str(e)}
#     if not res: return {"cols": cols, "rows": [], "every": 1, "error": PTS["error"]}
#     lst, rising = PTS["list"], set(res["rising"])
#     rows = [[lst[i][5], lst[i][4], round(v, 1), rt_class(v), lst[i][1], PREF_KO[lst[i][2]] if lst[i][2] < len(PREF_KO) else "", lst[i][0], 1 if i in rising else 0]
#             for i, v in sorted(res["pts"], key=lambda x: x[1])]  # 센 곳이 위에 그려지게
#     return {"cols": cols, "rows": rows, "every": 1, "ts": int(parse(res["t"]).timestamp())}


# def ring(lon, lat, km_r, n=72):
#     k = math.cos(math.radians(lat))
#     return [[round(lon + km_r / (111.32 * k) * math.sin(2 * math.pi * i / n), 4), round(lat + km_r / 111.32 * math.cos(2 * math.pi * i / n), 4)] for i in range(n + 1)]


# def layer_eew(q):
#     """레이어 '긴급지진속보' — 진앙(작은 원)과 지금쯤 P파·S파가 닿았을 원 (일정 속도 어림, 공식 계산이 아니다). 발생 5분 뒤까지"""
#     empty = {"type": "FeatureCollection", "features": [], "every": 1}
#     try:
#         t = now_t(); e = eew_at(t)
#     except (RuntimeError, ValueError):
#         return dict(empty, every=5)
#     if not e or e.get("is_cancel") == "true" or not e.get("origin_time"): return empty
#     try:
#         sec = (parse(t) - parse(e["origin_time"])).total_seconds()
#         lat, lon = float(e["latitude"]), float(e["longitude"])
#     except (ValueError, TypeError):
#         return empty
#     if not 0 <= sec <= 300: return empty
#     depth = float(re.sub(r"[^\d.]", "", e.get("depth") or "") or 10)
#     props = {"name": e.get("region_name") or "", "mag": e.get("magunitude") or "", "depth": e.get("depth") or "", "shindo": SHINDO_KO.get((e.get("calcintensity") or "").replace("弱", "-").replace("強", "+"), e.get("calcintensity") or ""),
#              "num": f"제{e.get('report_num') or ''}보" + (" · 최종" if e.get("is_final") == "true" else ""), "alert": ("경보" if e.get("alertflg") == "警報" else "예보") + (" · 훈련" if e.get("is_training") == "true" else ""),
#              "ts": int(parse(e["origin_time"]).timestamp())}
#     feats = []
#     for kind, v in (("S", VS), ("P", VP)):
#         r2 = (v * sec) ** 2 - depth ** 2
#         if r2 > 0: feats.append({"type": "Feature", "properties": dict(props, kind=kind), "geometry": {"type": "Polygon", "coordinates": [ring(lon, lat, math.sqrt(r2))]}})
#     feats.append({"type": "Feature", "properties": dict(props, kind="epi"), "geometry": {"type": "Polygon", "coordinates": [ring(lon, lat, 6, 24)]}})
#     return {"type": "FeatureCollection", "features": feats, "every": 1}


def where(cod):  # '+32.4+130.6-10000/' → (위도, 경도, 깊이 km)
    m = re.match(r"^([+-][\d.]+)([+-][\d.]+)(?:([+-]\d+))?/", cod or "")
    return (float(m.group(1)), float(m.group(2)), abs(int(m.group(3))) / 1000 if m.group(3) else None) if m else None


def layer_jma(q):
    """레이어 '기상청 지진 정보' — 기상청 지진 목록(1분 보관)을 지진마다 하나로: 진원은 진원이 있는 마지막 발표, 진도는 진도가 있는 마지막 발표. 7일 안, 진원이 있는 것"""
    cols = ["lon", "lat", "mag", "name", "ts", "depth", "maxi", "shindo", "prefs", "title", "en"]
    if JMA["rows"] is None or time.time() - JMA["at"] > 60:
        try:
            lst = requests.get(JMA_LIST, timeout=10, headers={"User-Agent": "Mozilla/5.0 (AISiLa Terminal; personal viewer)"}).json()
            by = {}
            for x in sorted(lst if isinstance(lst, list) else [], key=lambda x: str(x.get("rdt") or "")):
                if not x.get("eid") or x.get("ift") == "取消": continue
                qd = by.setdefault(x["eid"], {})
                at = where(x.get("cod"))
                if at: qd.update(lat=at[0], lon=at[1], depth=at[2], anm=x.get("anm") or "", en=x.get("en_anm") or "", mag=x.get("mag") or "")
                if x.get("maxi"): qd["maxi"] = x["maxi"]
                if isinstance(x.get("int"), list) and x["int"]: qd["int"] = x["int"]
                qd.setdefault("at", x.get("at")); qd["ttl"] = x.get("ttl") or ""
            rows, cut = [], time.time() - 7 * 86400
            rank = ["1", "2", "3", "4", "5-", "5+", "6-", "6+", "7"]
            for eid, qd in by.items():
                if qd.get("lat") is None: continue
                try: ts = int(datetime.fromisoformat(qd["at"]).timestamp())
                except (TypeError, ValueError): continue
                if ts < cut: continue
                prefs = sorted(qd.get("int") or [], key=lambda p: -rank.index(p.get("maxi")) if p.get("maxi") in rank else 0)
                text = " · ".join(f"{PREF_KO[int(p['code'])] if str(p.get('code', '')).isdigit() and int(p['code']) < len(PREF_KO) else p.get('code')} {SHINDO_KO.get(p.get('maxi'), p.get('maxi') or '')}" for p in prefs[:12])
                mx = qd.get("maxi") or ""
                rows.append([round(qd["lon"], 3), round(qd["lat"], 3), float(qd["mag"]) if re.match(r"^[\d.]+$", str(qd.get("mag") or "")) else 0, qd.get("anm") or "진원 조사 중", ts,
                             round(qd["depth"]) if qd.get("depth") is not None else None, mx, SHINDO_KO.get(mx, mx or "–"), text, qd.get("ttl") or "", qd.get("en") or ""])
            rows.sort(key=lambda r: r[4])  # 새것이 위에 그려지게
            JMA.update(at=time.time(), rows=rows, error="")
        except Exception as e:
            JMA.update(at=time.time() - 30, error=f"기상청 지진 목록을 받지 못했습니다 ({type(e).__name__})")  # 30초 뒤 다시
            if JMA["rows"] is None: return {"cols": cols, "rows": [], "every": 30, "error": JMA["error"]}
    return {"cols": cols, "rows": JMA["rows"], "every": 60}


# LAYERS = {"jp_shake": layer_shake, "jp_eew": layer_eew, "jp_jma": layer_jma}
LAYERS = {"jp_jma": layer_jma}
