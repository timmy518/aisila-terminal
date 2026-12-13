"""일본 쓰나미 — 관제 탭 일본 지도의 '쓰나미' 레이어와 지진 창의 쓰나미 칸 (2026-10-27 사용자 "1번과 2번 순차적으로 진행하고 2번은 열쇠신청방법을 알려주고 칸 만들어둬").

① 공식: 일본 기상청(気象庁) 쓰나미 경보·주의보·예보 — https://www.jma.go.jp/bosai/tsunami/data/list.json 의 발표마다 상세 파일
   · VTSE41 경보·주의보·예보: 예보구역(66곳)마다 종류 · 예상 최대 높이 · 1파 도달 예상 시각(또는 '도달 중으로 추정' 같은 상태)
   · VTSE51 쓰나미 정보: 해안 관측점의 관측 높이 · VTSE52 먼바다 쓰나미 관측: GPS 파랑계·해저 수압계 관측과 그로 어림한 해안 높이
   지진마다 마지막 VTSE41 이 그 지진의 지금 상태다(해제되면 그 발표에서 구역들이 '해제'·'쓰나미 없음'으로 바뀐다).
   구역 선은 일본 기상청 공식 GIS를 가공한 atlas_data/jp_tsunami/areas.json에서 읽는다. 출처와 가공 내역은 파일 끝에 있다.
   ※ VTSE51·VTSE52 의 실제 JSON 모양은 아직 실제 발표로 보지 못했다(기상청 XML 구조 Tsunami/Observation/Item/Station 대로 읽고, 이름이 조금 달라도 읽히게 너그럽게 읽는다).
② NOAA DART 심해 쓰나미 부표 (미국 정부 자료, 자유 이용): 일본 둘레 12곳. 평소 15분 값이 1시간마다 올라오고, 부표가 스스로 해수면 이상을 감지하면
   '이벤트 모드'(1분·15초 값, 바로 올라옴)로 바뀐다. 이벤트 모드 여부는 NOAA 부표의 판단 그대로 · 편차(cm)는 앞 3시간 값으로 조석을 어림해 뺀 우리 계산 — 공식 아님.
   파일 앞 8KB(최근 이틀쯤)만 받는다(Range). 화면이 부를 때만, 5분에 한 번(이벤트 모드인 부표가 있으면 1분).
③ 해안 조위계는 따로 — 한국 국립해양조사원 kr_tide.py(data_go_kr_key) · 일본·러시아·부산·사이판 IOC 해수면 감시 ioc_tide.py(ioc_slsmf_key). 알림은 quake_alerts.py.

  GET /jp/quake/tsunami → {"jma": {...}, "dart": [...]}  (지진 창이 30초마다)
  레이어: live/jp_tsunami (구역 선 + 구역마다 높이 표지) · live/jp_dart (부표)"""
import json
import math
import os
import re
import threading
import time
from datetime import datetime, timezone

import requests
from fastapi import APIRouter

router = APIRouter(prefix="/jp/quake")
HTTP = requests.Session()
HTTP.headers.update({"User-Agent": "Mozilla/5.0 (AISiLa Terminal; personal viewer)"})
HERE = os.path.dirname(os.path.abspath(__file__))
AREAS_FILE = os.path.join(HERE, "atlas_data", "jp_tsunami", "areas.json")
TSU_LIST = "https://www.jma.go.jp/bosai/tsunami/data/list.json"
TSU_DATA = "https://www.jma.go.jp/bosai/tsunami/data/"
LOCK = threading.Lock()

# 쓰나미 경보 등 종류 코드 (기상청 防災情報XML 코드표) → (한국어, 세기 순위, 색)
KIND = {"52": ("대형 쓰나미 경보", 4, "#c800ff"), "53": ("대형 쓰나미 경보", 4, "#c800ff"), "51": ("쓰나미 경보", 3, "#ff2800"), "62": ("쓰나미 주의보", 2, "#faf500"),
        "71": ("쓰나미 예보 (해수면 변동)", 1, "#3fa9f5"), "72": ("쓰나미 예보 (해수면 변동)", 1, "#3fa9f5"), "73": ("쓰나미 예보 (해수면 변동)", 1, "#3fa9f5")}
WARN = {"52", "53", "51", "62"}  # 자동 확대하는 종류 (예보는 옮기지 않는다)
# 동해(日本海)·대한해협 쪽 예보구역 — 한국 동해안·남해안에 닿을 수 있는 쪽 (1983·1993 동해 지진해일은 일본 쪽 발생 뒤 1시간 20분~1시간 40분 뒤 울릉도·동해안) — 한국 탭이 쓴다 (2026-10-27)
EAST_SEA = {"110", "111", "200", "230", "240", "340", "341", "350", "360", "361", "370", "500", "520", "540", "550", "551", "700", "711", "720", "730", "731"}
COND_KO = {"津波到達中と推測": "도달 중으로 추정", "第１波の到達を確認": "1파 도달 확인", "第1波の到達を確認": "1파 도달 확인", "ただちに津波来襲と予測": "곧 도달 예측",
           "巨大": "거대", "高い": "높음", "観測中": "관측 중", "上昇中": "오르는 중", "欠測": "결측", "微弱": "미약", "推定中": "어림 중", "早いところでは既に津波到達と推定": "이미 도달로 추정"}
INIT_KO = {"押し": "밀물(押し)", "引き": "썰물(引き)"}


def items(x): return x if isinstance(x, list) else [x] if isinstance(x, dict) else []


def txt(v):
    """값이 글이면 그대로, {'value': …, 'description': …} 같은 꾸러미면 쓸 만한 것을 골라 글로"""
    if v is None: return ""
    if isinstance(v, dict):
        for k in ("value", "#text", "text", "description", "Name", "name"):
            if v.get(k) not in (None, ""): return str(v[k])
        return ""
    return str(v)


def epoch(s):
    try: return int(datetime.fromisoformat(str(s)).timestamp())
    except (TypeError, ValueError): return None


def ko(s): return COND_KO.get(s, s)


def height_text(h):
    """예상·관측 높이 → 짧은 글 (표지에 쓴다): '10m超'→'10m+', '5'→'5m', '<0.2'→'<0.2m', '巨大'→'거대'"""
    h = txt(h).strip()
    if not h: return ""
    if h in COND_KO: return COND_KO[h]
    h = h.replace("ｍ", "m").replace("．", ".").replace("超", "+").replace("＜", "<").replace("＞", ">")
    m = re.match(r"^([<>]?)\s*([\d.]+)\s*m?\s*(\+?)$", h)
    if m: return f"{m.group(1)}{m.group(2)}m{m.group(3)}"
    return h


AREAS = {"data": None}


def _valid_area(area):
    """잘못된 좌표 하나가 전체 구역의 표시와 자동 확대를 막지 않도록 구역별로 걸러낸다."""
    def number(x):
        return type(x) in (int, float) and -180 <= x <= 180

    box = area.get("bbox")
    if not (isinstance(box, list) and len(box) == 4 and all(map(number, box))):
        return False
    west, south, east, north = box
    if not (120 <= west < east <= 155 and 20 <= south < north <= 47):
        return False

    def point(p):
        return (isinstance(p, list) and len(p) == 2 and all(map(number, p))
                and west <= p[0] <= east and south <= p[1] <= north)

    lines = area.get("lines")
    return (isinstance(area.get("name"), str) and bool(area["name"]) and point(area.get("label"))
            and isinstance(lines, list) and bool(lines)
            and all(isinstance(line, list) and len(line) >= 2 and all(map(point, line))
                    and any(p != line[0] for p in line[1:]) for line in lines))


def _read_areas(path):
    try:
        with open(path, encoding="utf-8") as f:
            body = json.load(f)
    except (OSError, ValueError, RecursionError):
        return {}
    rows = body.get("areas") if isinstance(body, dict) else None
    if not isinstance(rows, dict):
        return {}
    return {code: area for code, area in rows.items()
            if re.fullmatch(r"[0-9]{3}", code) and isinstance(area, dict) and _valid_area(area)}


def areas():
    if AREAS["data"] is None:
        data = _read_areas(AREAS_FILE)
        AREAS["data"] = data
    return AREAS["data"]


CACHE = {"list": (0.0, None), "state": (0.0, None)}
DETAIL = {}  # 파일 이름 -> 상세 (발표 파일은 바뀌지 않는다)


def detail(name):
    if name in DETAIL: return DETAIL[name]
    body = HTTP.get(TSU_DATA + name, timeout=15).json()
    if len(DETAIL) > 60: DETAIL.pop(next(iter(DETAIL)))
    DETAIL[name] = body
    return body


def kind_of(name): return (re.search(r"_(VTSE\d\d)_", name or "") or [None, ""])[1]


def tsunami_state():
    """지금 발령 중인 것(30초 보관). 지진마다 마지막 VTSE41 의 살아 있는 구역을 모아, 구역이 겹치면 센 쪽"""
    with LOCK:
        at, st = CACHE["state"]
        if st is not None and time.time() - at < 30: return st
        st = {"areas": [], "obs": [], "offshore": [], "estimate": [], "events": [], "level": 0, "key": "", "bbox": None, "east_key": "", "east_bbox": None, "error": "", "at": int(time.time())}
        try:
            lst = HTTP.get(TSU_LIST, timeout=12).json()
        except Exception as e:
            st["error"] = f"기상청 쓰나미 목록을 받지 못했습니다 ({type(e).__name__})"
            CACHE["state"] = (time.time() - 20, st); return st
        last = {}  # (eid, VTSE41/51/52) -> 마지막 발표
        for x in sorted(lst if isinstance(lst, list) else [], key=lambda x: str(x.get("rdt") or "")):
            k = kind_of(x.get("json"))
            if x.get("eid") and k: last[(x["eid"], k)] = x
        now, best = time.time(), {}
        for (eid, k), x in last.items():
            if k != "VTSE41" or x.get("ift") == "取消": continue
            rdt = epoch(x.get("rdt"))
            if rdt is None or now - rdt > 48 * 3600: continue
            try: d = detail(x["json"])
            except Exception as e:
                st["error"] = f"쓰나미 발표 상세를 받지 못했습니다 ({type(e).__name__})"; continue
            valid = epoch((d.get("Head") or {}).get("ValidDateTime"))
            if valid and valid < now: continue  # 예보는 유효 시각이 지나면 끝
            body = d.get("Body") or {}
            alive = []
            for it in items(((body.get("Tsunami") or {}).get("Forecast") or {}).get("Item")):
                code = str(((it.get("Area") or {}).get("Code")) or ""); kc = str((((it.get("Category") or {}).get("Kind")) or {}).get("Code") or "")
                if kc not in KIND: continue
                fh, mh = it.get("FirstHeight") or {}, it.get("MaxHeight") or {}
                alive.append({"code": code, "name": (it.get("Area") or {}).get("Name") or "", "en": (it.get("Area") or {}).get("enName") or "", "kcode": kc, "kind": KIND[kc][0],
                              "lvl": KIND[kc][1], "color": KIND[kc][2], "height": height_text(mh.get("TsunamiHeight") or mh.get("Condition")),
                              "arrival": epoch(fh.get("ArrivalTime")), "cond": ko(txt(fh.get("Condition"))), "eid": eid})
            if not alive: continue
            eq = items(body.get("Earthquake"))[0] if items(body.get("Earthquake")) else {}
            hyp = (eq.get("Hypocenter") or {}).get("Area") or {}
            st["events"].append({"eid": eid, "rdt": rdt, "title": (d.get("Head") or {}).get("Title") or x.get("ttl") or "", "headline": txt(((d.get("Head") or {}).get("Headline") or {}).get("Text")),
                                 "anm": hyp.get("Name") or x.get("anm") or "", "en": hyp.get("enName") or x.get("en_anm") or "", "mag": txt(eq.get("Magnitude")) or x.get("mag") or "",
                                 "origin": epoch(eq.get("OriginTime")), "valid": valid, "top": max(a["lvl"] for a in alive)})
            for a in alive:
                if a["code"] not in best or a["lvl"] > best[a["code"]]["lvl"]: best[a["code"]] = a
            for k2, key in (("VTSE51", "obs"), ("VTSE52", "offshore")):  # 같은 지진의 관측
                y = last.get((eid, k2))
                if not y or y.get("ift") == "取消": continue
                try: st[key] += observed(detail(y["json"]), eid)
                except Exception: pass
                if k2 == "VTSE52":
                    try: st["estimate"] += estimated(detail(y["json"]), eid)
                    except Exception: pass
        A = areas()
        st["areas"] = sorted(best.values(), key=lambda a: (-a["lvl"], a["code"]))
        for a in st["areas"]: a["label"] = (A.get(a["code"]) or {}).get("label")
        st["level"] = max([a["lvl"] for a in st["areas"]] or [0])
        warn = [a for a in st["areas"] if a["kcode"] in WARN]
        st["key"] = "|".join(f"{a['code']}:{a['kcode']}" for a in sorted(warn, key=lambda a: a["code"]))  # 바뀌면(새 경보·높아짐) 화면이 자동 확대
        east = [a for a in warn if a["code"] in EAST_SEA]  # 한국 탭: 동해·대한해협 쪽 경보·주의보만
        st["east_key"] = "|".join(f"{a['code']}:{a['kcode']}" for a in sorted(east, key=lambda a: a["code"]))
        eb = [A[a["code"]]["bbox"] for a in east if a["code"] in A]
        st["east_bbox"] = [min(b[0] for b in eb), min(b[1] for b in eb), max(b[2] for b in eb), max(b[3] for b in eb)] if eb else None
        for a in st["areas"]: a["east"] = a["code"] in EAST_SEA
        bb = [A[a["code"]]["bbox"] for a in warn if a["code"] in A]
        if bb: st["bbox"] = [min(b[0] for b in bb), min(b[1] for b in bb), max(b[2] for b in bb), max(b[3] for b in bb)]
        for key in ("obs", "offshore"): st[key].sort(key=lambda o: -(o.get("h") or 0))
        CACHE["state"] = (time.time(), st)
        return st


def _num(h):
    m = re.search(r"[\d.]+", h or "")
    try: return float(m.group(0)) if m else None
    except ValueError: return None


def observed(d, eid):
    """VTSE51·VTSE52 의 관측점: Tsunami/Observation/Item/Station"""
    out = []
    for it in items((((d.get("Body") or {}).get("Tsunami") or {}).get("Observation") or {}).get("Item")):
        area = txt((it.get("Area") or {}).get("Name"))
        for s in items(it.get("Station")):
            fh, mh = s.get("FirstHeight") or {}, s.get("MaxHeight") or {}
            h = height_text(mh.get("TsunamiHeight"))
            out.append({"name": txt(s.get("Name")), "en": txt(s.get("enName")), "code": txt(s.get("Code")), "area": area, "sensor": txt(s.get("Sensor")),
                        "first": epoch(fh.get("ArrivalTime")), "init": INIT_KO.get(txt(fh.get("Initial")), txt(fh.get("Initial"))), "fcond": ko(txt(fh.get("Condition"))),
                        "max_at": epoch(mh.get("DateTime")), "height": h, "h": _num(h), "cond": ko(txt(mh.get("Condition"))), "eid": eid})
    return out


def estimated(d, eid):
    """VTSE52 의 '먼바다 관측으로 어림한 해안 높이': Tsunami/Estimation/Item"""
    out = []
    for it in items((((d.get("Body") or {}).get("Tsunami") or {}).get("Estimation") or {}).get("Item")):
        fh, mh = it.get("FirstHeight") or {}, it.get("MaxHeight") or {}
        h = height_text(mh.get("TsunamiHeight") or mh.get("Condition"))
        out.append({"name": txt((it.get("Area") or {}).get("Name")), "arrival": epoch(fh.get("ArrivalTime")), "fcond": ko(txt(fh.get("Condition"))), "height": h, "h": _num(h), "eid": eid})
    return out


def layer_tsunami(q):
    """레이어 '쓰나미 경보·주의보·예보' — 살아 있는 구역의 해안선(색 = 종류) + 구역마다 예상 높이 표지"""
    st, A, feats = tsunami_state(), areas(), []
    for a in st["areas"]:
        geo = A.get(a["code"])
        if not geo: continue
        props = {k: a[k] for k in ("code", "name", "en", "kcode", "kind", "height", "cond")}
        props.update(arrival=a["arrival"] or "", b=a["height"] or a["kind"].split(" (")[0])
        for line in geo["lines"]: feats.append({"type": "Feature", "properties": props, "geometry": {"type": "LineString", "coordinates": line}})
        if geo.get("label"): feats.append({"type": "Feature", "properties": props, "geometry": {"type": "Point", "coordinates": geo["label"]}})
    out = {"type": "FeatureCollection", "features": feats, "every": 30}
    if st["error"]: out["error"] = st["error"]
    return out


# ---------------------------------------------------------------- NOAA DART 부표
DART = {  # 번호: (위도, 경도, 이름) — NDBC activestations.xml (2026-10-27)
    "21413": (32.651, 148.110, "도쿄 남동 700해리"), "21418": (38.840, 148.753, "도쿄 북동 450해리"), "21419": (44.401, 155.653, "쿠릴 열도 남동"),
    "21416": (48.126, 163.355, "캄차카반도 남동"), "21420": (28.980, 134.973, "미야자키 남동 260해리"), "52404": (20.625, 132.228, "필리핀해 북부"),
    "52405": (12.992, 132.232, "필리핀해 남부"), "52401": (19.282, 155.759, "사이판 북동"), "52402": (11.928, 153.876, "사이판 남동"),
    "21414": (48.977, 178.199, "알류샨 암치트카 남쪽"), "21415": (50.120, 171.867, "알류샨 아투 남쪽"), "46413": (48.031, -173.766, "알류샨 애덕 남남동")}
DART_URL = "https://www.ndbc.noaa.gov/data/realtime2/{}.dart"
DART_CACHE = {"at": 0.0, "rows": None}
STALE_H = 6  # 시간. 마지막 값이 이만큼 넘게 오래되면 '끊김' (평소에도 1시간마다만 올라온다)


def dart_one(sid):
    res = HTTP.get(DART_URL.format(sid), headers={"Range": "bytes=0-8191"}, timeout=20)
    if res.status_code not in (200, 206): raise RuntimeError(f"HTTP {res.status_code}")
    rows = []
    for line in res.text.splitlines():
        t = line.split()
        if len(t) < 8 or t[0].startswith("#"): continue
        try: rows.append((int(datetime(int(t[0]), int(t[1]), int(t[2]), int(t[3]), int(t[4]), int(t[5]), tzinfo=timezone.utc).timestamp()), int(t[6]), float(t[7])))  # 파일 시각은 UTC
        except ValueError: continue  # 잘린 마지막 줄 등
    return sorted(rows)


def dart_eval(rows):
    """→ (마지막 시각, 형태, 수심 m, 편차 cm, 이벤트 시작). 형태: 1 = 15분(평소), 2 = 1분, 3 = 15초(이벤트 모드)"""
    if not rows: return None
    ts, typ, h = rows[-1]
    ev = [r for r in rows if r[1] in (2, 3) and ts - r[0] <= 4 * 3600]
    base = [r for r in rows if ts - 3 * 3600 <= r[0] < ts - 60]
    dev = None
    if len(base) >= 6:  # 앞 3시간을 2차식으로 맞춰 지금 값과 비교 (조석 어림 빼기)
        t0 = base[0][0]; X = [(r[0] - t0) / 3600 for r in base]; Y = [r[2] for r in base]
        n = len(X); sx = [sum(x ** k for x in X) for k in range(5)]; sy = [sum((x ** k) * y for x, y in zip(X, Y)) for k in range(3)]
        M = [[sx[i + j] for j in range(3)] + [sy[i]] for i in range(3)]
        try:
            for c in range(3):  # 가우스 소거
                p = max(range(c, 3), key=lambda r: abs(M[r][c])); M[c], M[p] = M[p], M[c]
                for r in range(3):
                    if r != c:
                        fct = M[r][c] / M[c][c]; M[r] = [a - fct * b for a, b in zip(M[r], M[c])]
            a = [M[i][3] / M[i][i] for i in range(3)]; x = (ts - t0) / 3600
            dev = round((h - (a[0] + a[1] * x + a[2] * x * x)) * 100, 1)
        except ZeroDivisionError: dev = None
    return ts, ("event" if ev else "normal"), h, dev, (min(r[0] for r in ev) if ev else None)


def dart_state():
    with LOCK:
        rows = DART_CACHE["rows"]
        fresh = 60 if rows and any(r["mode"] == "event" for r in rows) else 300
        if rows is not None and time.time() - DART_CACHE["at"] < fresh: return rows
    out = []
    for sid, (lat, lon, name) in DART.items():
        r = {"id": sid, "lat": lat, "lon": lon, "name": name, "mode": "stale", "ts": None, "h": None, "dev": None, "since": None, "error": ""}
        try:
            ev = dart_eval(dart_one(sid))
            if ev:
                r.update(ts=ev[0], mode=ev[1], h=round(ev[2], 3), dev=ev[3], since=ev[4])
                if time.time() - ev[0] > STALE_H * 3600: r.update(mode="stale", dev=None)  # 끊긴 부표의 편차는 뜻이 없다
        except Exception as e:
            r["error"] = str(e) if isinstance(e, RuntimeError) else type(e).__name__  # 예: HTTP 404 (부표가 떠내려가 파일이 없어짐)
        out.append(r)
        time.sleep(0.3)  # 한 줄로 천천히
    with LOCK: DART_CACHE.update(at=time.time(), rows=out)
    return out


MODE_KO = {"event": "이벤트 모드 (부표가 해수면 이상 감지)", "normal": "평소 (15분 값, 1시간마다)", "stale": "자료 끊김"}
BADGE = {"event": "감지", "normal": "DART", "stale": "끊김"}


def layer_dart(q):
    """레이어 'DART 심해 쓰나미 부표' — 부표마다 상태 표지"""
    cols = ["lon", "lat", "b", "mode", "id", "name", "state", "h", "dev", "ts", "since"]
    rows = [[r["lon"], r["lat"], BADGE[r["mode"]], r["mode"], r["id"], r["name"], MODE_KO[r["mode"]] + (f" · {r['error']}" if r["error"] else ""), r["h"], r["dev"], r["ts"], r["since"]] for r in dart_state()]
    return {"cols": cols, "rows": rows, "every": 60}


@router.get("/tsunami")
def tsunami():
    """지진 창의 쓰나미 칸: 기상청 발령 상태 + 이벤트 모드인 DART 부표"""
    try: dart = [r for r in dart_state() if r["mode"] == "event"]
    except Exception: dart = []
    return {"jma": tsunami_state(), "dart": dart}


LAYERS = {"jp_tsunami": layer_tsunami, "jp_dart": layer_dart}

# 쓰나미 예보구역 출처는 일본 기상청(気象庁) 「津波予報区」 공식 GIS입니다.
# https://www.data.jma.go.jp/developer/gis.html (20240520_AreaTsunami_GIS.zip)
# AISiLa Terminal에서 미귀속 4건을 제외한 66개 구역의 해안선을 연결·단순화하고 작은 폐곡선을 생략했습니다.
# 좌표는 소수 셋째 자리로 반올림하고 표지 위치와 구역 범위를 계산해 JSON으로 변환했습니다.
