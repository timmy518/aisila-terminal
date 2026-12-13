"""기상청 API허브(apihub.kma.go.kr) — 관제 탭 대한민국 지도의 기상청 레이어와 '기상청 자료실' (2026-10-12).

짜임:
  1. 호출 예산   기상청이 정한 하루 한도(20,000건 · 5GB)를 넘지 않게 여기서 센다. 한국 시각 날짜별로 data/kma_usage.json에 남긴다(다시 켜도 이어 센다).
                 18,000건 · 4.5GB에서 스스로 멈춘다. 자료실(사람이 직접 부르는 것)은 그 안에서 따로 4,000건 · 1.5GB · 분당 20건까지.
  2. 받기        hub(): 기상청을 부르는 단 하나의 길. 열쇠(kma_key)는 여기서만 붙이고, 응답·오류 글에서 지운다 (사이트가 로그인 없이 열려 있다).
  3. 지점 정보   stations(): 관측 지점의 좌표·이름. 한 주에 한 번만 받아 atlas_data/kma_stations.json에 둔다.
  4. 레이어      LIVE: 관제 지도의 레이어가 부르는 자료(live/kma_…). 전 지점을 한 번에 주는 호출 하나를 여러 레이어가 나눠 쓴다. 화면이 그 레이어를 볼 때만 받고,
                 자료가 새로 나오는 주기에 맞춰 붙잡아 둔다(상시 작업 없음).
  5. 자료실      kma_catalog.json(기상청 공개 안내에서 뽑은 API 658건)에 있는 주소·인자만 대신 부른다. 아무 주소나 불러 주는 통로가 아니다.
  6. 지진해일    기상청 지진해일 경보·주의보·정보(공식 발표)의 마지막 한 건을 60초마다(부를 때만) 받는다 → 대한민국 탭 '지진·쓰나미' 맨 앞 레이어(live/kma_tsunami)
                 · 한국 탭 쓰나미 알림 띠(/kma/tsunami) · 지진 알림(quake_alerts) · 조위계 쓰나미 근거(tsunami_gate — 공식 발표가 먼저). 자료·주기의 까닭은 그 칸 머리말.

atlas.py가 끝에서 attach()로 설정 읽기·붙잡기 함수를 넘겨주고 LIVE와 router를 가져간다. 응답 꼴은 2026-10-12에 실제 응답을 받아 확인했다."""
import atexit
import html
import json
import os
import re
import threading
import time
import xml.etree.ElementTree as ET
from collections import deque
from datetime import datetime, timedelta, timezone

import requests
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import Response

import secret_vault

router = APIRouter(prefix="/kma")
BASE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.getenv("TERMINAL_DATA_DIR") or os.path.join(BASE, "data")
SETTINGS_FILE, USAGE_FILE = os.path.join(DATA_DIR, "settings.json"), os.path.join(DATA_DIR, "kma_usage.json")
STN_FILE, CATALOG_FILE = os.path.join(BASE, "atlas_data", "kma_stations.json"), os.path.join(BASE, "kma_catalog.json")
HUB = "https://apihub.kma.go.kr"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"}
KST = timezone(timedelta(hours=9))
HTTP = requests.Session()


class KmaError(RuntimeError):
    """사용자에게 보여도 되는 오류 글 (열쇠·주소가 들어 있지 않다)"""


# ---------------------------------------------------------------- 설정 읽기·붙잡기 (atlas.py의 것을 받아 쓴다. 따로 돌릴 때는 아래의 간단한 것)
_MEM = {}


def _conf(name):
    if secret_vault.is_secret_key(name):
        return secret_vault.get_secret(name)
    hit = _MEM.get("settings")
    if not hit or time.time() - hit[0] > 10:
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f: hit = (time.time(), json.load(f))
        except Exception: hit = (time.time(), {})
        _MEM["settings"] = hit
    return str(hit[1].get(name) or "").strip()


def _cached(key, ttl, make):
    hit, now = _MEM.get(key), time.time()
    if hit and now - hit[0] < ttl: return hit[1]
    try: value = make()
    except Exception:
        if not hit: raise
        _MEM[key] = (now - ttl + min(60, ttl), hit[1])
        return hit[1]
    _MEM[key] = (now, value)
    return value


HOOK = {"conf": _conf, "cached": _cached}
def attach(conf=None, cached=None):
    if conf: HOOK["conf"] = conf
    if cached: HOOK["cached"] = cached
def conf(name): return HOOK["conf"](name)
def cached(key, ttl, make): return HOOK["cached"](key, ttl, make)


# ---------------------------------------------------------------- 1. 호출 예산
LIMIT = {"calls": 20000, "bytes": 5 * 1024 ** 3}            # 기상청이 정한 하루 한도
STOP = {"calls": 18000, "bytes": int(4.5 * 1024 ** 3)}      # 여기서 스스로 멈춘다
LAB = {"calls": 4000, "bytes": int(1.5 * 1024 ** 3), "minute": 20}  # 자료실 몫 (레이어가 쓸 몫을 남긴다)
PER_MINUTE = 90                                             # 전체 분당 상한 (잘못 짠 화면이 몰아 부르는 것을 막는다)
USE = {"day": "", "calls": 0, "bytes": 0, "lab_calls": 0, "lab_bytes": 0, "by": {}, "refused": 0, "last_error": ""}
USE_LOCK, RECENT, RECENT_LAB, SAVED = threading.Lock(), deque(), deque(), {"at": 0.0}


def today(): return datetime.now(KST).strftime("%Y-%m-%d")


def _roll():
    """날짜(한국 시각)가 바뀌었으면 계수기를 새로. 처음 불릴 때는 파일에 남은 오늘 치를 이어받는다"""
    day = today()
    if USE["day"] == day: return
    kept = {}
    if not USE["day"]:
        try:
            with open(USAGE_FILE, "r", encoding="utf-8") as f: kept = json.load(f)
        except Exception: kept = {}
    USE.update(day=day, calls=0, bytes=0, lab_calls=0, lab_bytes=0, by={}, refused=0, last_error="")
    if kept.get("day") == day:
        for k in ("calls", "bytes", "lab_calls", "lab_bytes", "refused"): USE[k] = int(kept.get(k) or 0)
        USE["by"] = {str(k): [int(v[0]), int(v[1])] for k, v in (kept.get("by") or {}).items() if isinstance(v, list) and len(v) == 2}


def _save(force=False):
    if not force and time.time() - SAVED["at"] < 5: return
    SAVED["at"] = time.time()
    try:
        tmp = USAGE_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f: json.dump({k: USE[k] for k in ("day", "calls", "bytes", "lab_calls", "lab_bytes", "by", "refused")}, f, ensure_ascii=False)
        os.replace(tmp, USAGE_FILE)
    except Exception: pass  # 못 적어도 세는 일은 메모리에서 계속한다


atexit.register(lambda: _save(True))  # 서버를 끌 때 마지막 몇 건까지 적어 둔다


def book(tag, lab=False):
    """부르기 전에: 한도를 넘지 않는지 보고 한 건을 센다. 넘으면 부르지 않고 KmaError"""
    with USE_LOCK:
        _roll()
        now = time.time()
        for q in (RECENT, RECENT_LAB):
            while q and now - q[0] > 60: q.popleft()
        why = ""
        if USE["calls"] >= STOP["calls"] or USE["bytes"] >= STOP["bytes"]: why = f"오늘 기상청 호출을 멈췄습니다 (하루 한도 보호: {USE['calls']:,}건 · {USE['bytes'] / 1024 ** 2:,.0f}MB). 한국 시각 자정에 다시 열립니다"
        elif len(RECENT) >= PER_MINUTE: why = "기상청 호출이 1분에 너무 많습니다. 잠시 뒤 다시"
        elif lab and (USE["lab_calls"] >= LAB["calls"] or USE["lab_bytes"] >= LAB["bytes"]): why = f"자료실이 오늘 쓸 몫을 다 썼습니다 ({USE['lab_calls']:,}건). 한국 시각 자정에 다시 열립니다"
        elif lab and len(RECENT_LAB) >= LAB["minute"]: why = f"자료실 호출은 1분에 {LAB['minute']}건까지입니다. 잠시 뒤 다시"
        if why:
            USE["refused"] += 1
            raise KmaError(why)
        USE["calls"] += 1; RECENT.append(now)
        if lab: USE["lab_calls"] += 1; RECENT_LAB.append(now)
        USE["by"].setdefault(tag, [0, 0])[0] += 1


def spent(tag, size, lab=False):
    with USE_LOCK:
        USE["bytes"] += size
        if lab: USE["lab_bytes"] += size
        USE["by"].setdefault(tag, [0, 0])[1] += size
        _save()


def usage():
    with USE_LOCK:
        _roll()
        return {"day": USE["day"], "calls": USE["calls"], "bytes": USE["bytes"], "lab_calls": USE["lab_calls"], "lab_bytes": USE["lab_bytes"], "refused": USE["refused"], "limit": LIMIT, "stop": STOP, "lab": LAB,
                "stopped": USE["calls"] >= STOP["calls"] or USE["bytes"] >= STOP["bytes"], "by": dict(sorted(USE["by"].items(), key=lambda kv: -kv[1][0])), "last_error": USE["last_error"], "key": bool(conf("kma_key"))}


# ---------------------------------------------------------------- 2. 받기
HUB_LINE, HUB_LAST, HUB_GAP = threading.Lock(), {"at": 0.0}, 0.25


def text_of(body):
    try: return body.decode("utf-8")
    except UnicodeDecodeError: return body.decode("cp949", "replace")


def hub(path, params=None, tag="etc", lab=False, cap=8_000_000, timeout=40):
    """기상청 API허브를 한 번 부른다 → (본문, 종류, 잘렸는가). 본문은 cap 바이트까지만 받는다. 200이 아니면 열쇠를 지운 오류 글로 KmaError"""
    key = conf("kma_key")
    if not key: raise KmaError("kma_key가 없습니다")
    book(tag, lab)
    res = None
    HUB_LINE.acquire()  # 기상청은 한 줄로 부른다: 여러 레이어를 한꺼번에 켜도 앞의 것이 끝난 뒤 조금 쉬고 다음 것을 (몰아 부르면 504가 돌아온다)
    try:
        wait = HUB_GAP - (time.time() - HUB_LAST["at"])
        if wait > 0: time.sleep(wait)
        res = HTTP.get(HUB + path, params={**(params or {}), "authKey": key}, headers=UA, timeout=timeout, stream=True)
        parts, size = [], 0
        for part in res.iter_content(65536):  # 한 번에 읽으라고 하면 먼저 온 조각만 주고 끝나는 응답이 있다 (기상청의 nph- 주소들은 길이를 알리지 않고 조금씩 보낸다): 끝날 때까지 이어 읽는다
            parts.append(part); size += len(part)
            if size > cap: break
        body = b"".join(parts)
        status, kind = res.status_code, res.headers.get("Content-Type", "")
    except Exception as e:
        USE["last_error"] = f"{time.strftime('%H:%M')} {tag}: 연결 실패 ({type(e).__name__})"
        raise KmaError(f"기상청 API허브 연결 실패 ({type(e).__name__})") from None  # 원래 오류에는 열쇠가 든 주소가 있어 잇지 않는다
    finally:
        if res is not None: res.close()
        HUB_LAST["at"] = time.time()
        HUB_LINE.release()
    spent(tag, len(body), lab)
    if status != 200:
        said = " ".join(text_of(body[:600]).replace(key, "…").split())
        m = re.search(r'"message"\s*:\s*"([^"]+)"', said)
        USE["last_error"] = f"{time.strftime('%H:%M')} {tag}: HTTP {status} {(m.group(1) if m else said)[:80]}"
        raise KmaError(f"기상청 API허브 HTTP {status}: {(m.group(1) if m else said)[:140]}")
    return body[:cap], kind, len(body) > cap


def hub_text(path, params=None, tag="etc", cap=8_000_000):
    body, _, _ = hub(path, params, tag, cap=cap)
    return text_of(body).replace(conf("kma_key") or "\0", "…")


# ---------------------------------------------------------------- 글 읽기 도구
def data_lines(text): return [l for l in text.splitlines() if l.strip() and not l.lstrip().startswith("#")]
def by_space(text): return [l.split() for l in data_lines(text)]
def by_comma(text):
    out = []
    for l in data_lines(text):
        cells = [c.strip() for c in l.split(",")]
        while cells and cells[-1] in ("", "="): cells.pop()
        if cells: out.append(cells)
    return out


def f(x, low=-0.5):
    """숫자로. low 이하(기상청의 '자료 없음' 표시: -9, -99, -999 …)이면 None. 음수가 있을 수 있는 값(기온)은 low를 낮춰 부른다"""
    try: v = float(x)
    except (TypeError, ValueError): return None
    return None if v != v or v <= low else v


def temp(x): return f(x, -90.0)
def turn(wd): return None if wd is None else round((wd + 180) % 360, 1)  # 바람이 불어 가는 쪽 (화살표를 돌릴 각도)
def epoch(text, zone=KST, pattern="%Y%m%d%H%M"):
    try: return int(datetime.strptime(str(text).strip()[:12], pattern).replace(tzinfo=zone).timestamp())
    except (TypeError, ValueError): return 0
def kst_now(back_min=0, step=1):
    t = datetime.now(KST) - timedelta(minutes=back_min)
    return t.replace(minute=t.minute - t.minute % step, second=0, microsecond=0)
def utc_now(back_min=0, step=1):
    t = datetime.now(timezone.utc) - timedelta(minutes=back_min)
    return t.replace(minute=t.minute - t.minute % step, second=0, microsecond=0)
def ymd(t): return t.strftime("%Y%m%d%H%M")
def table(cols, rows, **extra): return {"cols": cols, "rows": rows, **{k: v for k, v in extra.items() if v not in ("", None)}}
def odd(text, rows):
    """자료 줄을 하나도 못 읽었을 때 응답 앞머리를 알림으로 (꼴이 바뀌었거나 그 시각의 자료가 아직 없을 때 원인을 볼 수 있게)"""
    return "" if rows else "읽은 자료가 없습니다: " + " ".join(text.split())[:140]


# ---------------------------------------------------------------- 3. 지점 정보 (좌표·이름)
RE_KO = re.compile(r"[가-힣]")
STN_SRC = {"SFC": ("/api/typ01/url/stn_inf.php", {"inf": "SFC", "stn": "", "help": "0"}), "AWS": ("/api/typ01/url/stn_inf.php", {"inf": "AWS", "stn": "", "help": "0"}),
           "UPP": ("/api/typ01/url/stn_inf.php", {"inf": "UPP", "stn": "", "help": "0"}), "NKO": ("/api/typ01/url/stn_inf.php", {"inf": "NKO", "stn": "", "help": "0"}),
           "UV": ("/api/typ01/url/stn_inf.php", {"inf": "UV", "stn": "", "help": "0"}), "WPF": ("/api/typ01/url/stn_wpf.php", {"stn": "0", "raw": "0", "help": "0"}),
           "AIR": ("/api/typ02/openApi/SfcYearlyInfoService/getrAirStnLstTbl", {"pageNo": "1", "numOfRows": "200", "dataType": "JSON", "year": "2016"})}
STN, STN_BAD, STN_LOCK = {}, {}, threading.Lock()


def parse_stations(text):
    """지점 정보 글: 'STN LON LAT … 한글 이름 …' → {지점번호: [경도, 위도, 이름]}"""
    out = {}
    for t in by_space(text):
        if len(t) < 4: continue
        lon, lat = f(t[1], -181), f(t[2], -91)
        if lon is None or lat is None or not (-180 <= lon <= 180 and -90 <= lat <= 90): continue
        out[t[0]] = [round(lon, 4), round(lat, 4), next((x for x in t[3:] if RE_KO.search(x)), t[0])]
    return out


def parse_air_stations(text):
    out = {}
    def dig(x):
        if isinstance(x, dict):
            if "stn_id" in x and "lon" in x:
                lon, lat = f(x.get("lon"), -181), f(x.get("lat"), -91)
                if lon is not None and lat is not None: out[str(x["stn_id"])] = [round(lon, 4), round(lat, 4), str(x.get("stn_ko") or x["stn_id"])]
            for v in x.values(): dig(v)
        elif isinstance(x, list):
            for v in x: dig(v)
    try: dig(json.loads(text))
    except ValueError: pass
    return out


def stations(kind):
    """지점 표를 돌려준다. 한 주가 지났으면 다시 받고, 못 받으면 전에 받은 것을 쓴다. 받지 못한 직후 10분은 다시 부르지 않는다(호출을 아낀다)"""
    with STN_LOCK:
        if not STN:
            try:
                with open(STN_FILE, "r", encoding="utf-8") as fh: STN.update(json.load(fh))
            except Exception: pass
        hit, now = STN.get(kind), time.time()
        if hit and hit.get("rows") and now - hit.get("at", 0) < 7 * 86400: return hit["rows"]
        if now - STN_BAD.get(kind, 0) < 600: return (hit or {}).get("rows") or {}
        path, params = STN_SRC[kind]
        try:
            if kind != "AIR": params = {**params, "tm": ymd(kst_now())}
            text = hub_text(path, params, "stn")
            rows = parse_air_stations(text) if kind == "AIR" else parse_stations(text)
            if not rows: raise KmaError("지점 정보를 읽지 못했습니다")
        except KmaError:
            STN_BAD[kind] = now
            return (hit or {}).get("rows") or {}
        STN[kind] = {"at": now, "rows": rows}
        try:
            tmp = STN_FILE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh: json.dump(STN, fh, ensure_ascii=False)
            os.replace(tmp, STN_FILE)
        except Exception: pass
        return rows


def place(stn, *tables):
    for t in tables:
        hit = t.get(stn)
        if hit: return hit
    return None


# ---------------------------------------------------------------- 4. 레이어: 응답 글 → 표 (읽는 함수는 받기와 떼어 두어 본보기 응답으로 시험할 수 있다)
AWS_COLS = ["lon", "lat", "name", "ta", "hm", "ws", "wd", "to", "rn15", "rn60", "rnday", "ps", "td", "ts", "stn"]
def parse_aws(text, stn, sfc=None):
    """방재기상관측(AWS) 매분, 전 지점: TM,STN,WD1,WS1,WDS,WSS,WD10,WS10,TA,RE,RN15,RN60,RN12H,RNDAY,HM,PA,PS,TD"""
    rows, miss = [], 0
    for c in by_comma(text):
        if len(c) < 18: continue
        at = place(c[1], stn, sfc or {})
        if not at: miss += 1; continue
        wd, ws = f(c[6]), f(c[7])
        if ws is None: wd, ws = f(c[2]), f(c[3])
        rows.append([at[0], at[1], at[2], temp(c[8]), f(c[14]), ws, wd, turn(wd), f(c[10]), f(c[11]), f(c[13]), f(c[16]), temp(c[17]), epoch(c[0]), c[1]])
    return table(AWS_COLS, rows, miss=miss or None, note=odd(text, rows))


ASOS_COLS = ["lon", "lat", "name", "ta", "td", "hm", "ws", "wd", "to", "ps", "rn", "rnday", "sd", "vs", "ca", "tg", "ts", "stn"]
def parse_asos(text, stn):
    """종관기상관측(ASOS) 매시, 전 지점 (고정폭). 앞 22칸과 끝에서 센 자리(시정 -14, 지면온도 -10, 전운량 -21)를 쓴다. 풍향은 10도 단위, 시정은 10m 단위"""
    rows = []
    for t in by_space(text):
        if len(t) < 40: continue
        at = stn.get(t[1])
        if not at: continue
        wd, vs = f(t[2]), f(t[-14])
        wd = None if wd is None else wd * 10
        rows.append([at[0], at[1], at[2], temp(t[11]), temp(t[12]), f(t[13]), f(t[3]), wd, turn(wd), f(t[8]), f(t[15]), f(t[16]), f(t[21]), None if vs is None else round(vs / 100, 1),
                     f(t[-21]) if len(t) == 46 else None, temp(t[-10]), epoch(t[0]), t[1]])
    return table(ASOS_COLS, rows, note=odd(text, rows))


SEA_KO = {"B": "해양기상부이", "C": "파고부이", "D": "표류부이", "L": "등표", "N": "조위관측소", "F": "연안방재관측", "G": "파랑계", "J": "기상관측선"}
SEA_COLS = ["lon", "lat", "name", "kind", "tw", "wh", "ws", "wd", "to", "gst", "ta", "pa", "hm", "ts", "stn"]
def parse_sea(text):
    """해양 관측 종합(부이·파고부이·등표·연안방재·기상관측선), 전 지점: 종류,TM,STN,이름,LON,LAT,WH,WD,WS,GST,TW,TA,PA,HM"""
    last = {}
    for c in by_comma(text):
        if len(c) < 14: continue
        lon, lat = f(c[4], -181), f(c[5], -91)
        if lon is None or lat is None: continue
        wd = f(c[7])
        last[c[2]] = [round(lon, 4), round(lat, 4), c[3], SEA_KO.get(c[0], c[0]), temp(c[10]), f(c[6]), f(c[8]), wd, turn(wd), f(c[9]), temp(c[11]), f(c[12]), f(c[13]), epoch(c[1]), c[2]]
    rows = list(last.values())
    return table(SEA_COLS, rows, note=odd(text, rows))


SHIP_NAMES = {"22003": "기상1호", "1": "기상2000호"}
KSHIP_COLS = ["lon", "lat", "name", "ta", "hm", "ws", "wd", "to", "gst", "pa", "tw", "wh", "rn", "ts", "stn"]
def parse_kship(text):
    """선박기상관측(기상관측선과 배에 단 관측 장비): TM STN LON LAT WD WS WD_INS WS_INS TM TA … HM PA RN TW WH_MAX WH_SIG … 배마다 가장 새 줄만"""
    last = {}
    for t in by_space(text):
        if len(t) < 20: continue
        lon, lat = f(t[2], -181), f(t[3], -91)
        if lon is None or lat is None or (lon == 0 and lat == 0): continue
        if t[1] in last and last[t[1]][0] >= t[0]: continue
        wd = f(t[4])
        last[t[1]] = (t[0], [round(lon, 4), round(lat, 4), SHIP_NAMES.get(t[1], "관측 선박 " + t[1]), temp(t[9]), f(t[14]), f(t[5]), wd, turn(wd), f(t[7]), f(t[15]), temp(t[17]), f(t[19]), f(t[16]), epoch(t[0]), t[1]])
    rows = [v[1] for v in last.values()]
    return table(KSHIP_COLS, rows, note=odd(text, rows))


EAST_ASIA = (100.0, 0.0, 165.0, 60.0)  # 세계 선박·부이 자료에서 남길 범위 (서, 남, 동, 북)
GSHIP_COLS = ["lon", "lat", "name", "ta", "td", "hm", "ws", "wd", "to", "ps", "tw", "ts"]
def parse_gts_ship(text, box=EAST_ASIA):
    """세계 선박 관측(GTS SHIP): TM 이름 LAT LON … 10 WD 11 WS 12 TA 13 TD 14 HM 15 PA 16 PS … 30 TW. 범위 안의 것만, 배마다 가장 새 줄만"""
    last = {}
    for t in by_space(text):
        if len(t) < 31: continue
        lat, lon = f(t[2], -91), f(t[3], -181)
        if lon is None or lat is None or not (box[0] <= lon <= box[2] and box[1] <= lat <= box[3]): continue
        key = t[1] if t[1].upper() != "SHIP" else f"{t[1]}{lon}{lat}"
        if key in last and last[key][0] >= t[0]: continue
        wd = f(t[10])
        last[key] = (t[0], [lon, lat, t[1], temp(t[12]), temp(t[13]), f(t[14]), f(t[11]), wd, turn(wd), f(t[16]), temp(t[30]), epoch(t[0], timezone.utc)])
    rows = [v[1] for v in last.values()]
    return table(GSHIP_COLS, rows, note=odd(text, rows))


GBUOY_COLS = ["lon", "lat", "name", "tw", "ta", "ws", "wd", "to", "pa", "wh", "ts", "stn"]
def parse_gts_buoy(text, box=EAST_ASIA):
    """세계 부이 관측(GTS BUOY, 표류 부이 포함): TM STN LON LAT IW DU Q1 WD WS TA TD HM PA PS PT PR Q2 TW PW1 HW1 PW2 HW2"""
    last = {}
    for t in by_space(text):
        if len(t) < 18: continue
        lon, lat = f(t[2], -181), f(t[3], -91)
        if lon is None or lat is None or not (box[0] <= lon <= box[2] and box[1] <= lat <= box[3]): continue
        if t[1] in last and last[t[1]][0] >= t[0]: continue
        wd, wh = f(t[7]), (f(t[19]) if len(t) > 19 else None)
        last[t[1]] = (t[0], [lon, lat, "부이 " + t[1], temp(t[17]), temp(t[9]), f(t[8]), wd, turn(wd), f(t[12]), wh or None, epoch(t[0], timezone.utc), t[1]])
    rows = [v[1] for v in last.values()]
    return table(GBUOY_COLS, rows, note=odd(text, rows))


def ww_ko(code):
    """현천 번호 → 말 (기상청 안내: 0~2 맑음, 4 연무, 10 박무, 30 안개, 40~42 비, 50~59 안개비, 60~68 비, 71~76 눈)"""
    if code is None: return ""
    c = int(code)
    return "맑음" if c <= 2 else "연무" if c == 4 else "박무" if c == 10 else "안개" if 30 <= c < 40 else "비" if 40 <= c <= 42 or 60 <= c <= 68 else "안개비" if 50 <= c <= 59 else "눈" if 70 <= c <= 79 else f"현천 {c}"


VIS_COLS = ["lon", "lat", "name", "vis", "wx", "ww", "ts", "stn"]
def parse_vis(text, *names):
    """시정·현천(매분, 전 지점): TM STN LON LAT S VIS1 VIS10 WW1 WW15. 시정은 m → km"""
    rows = []
    for t in by_space(text):
        if len(t) < 9: continue
        lon, lat = f(t[2], -181), f(t[3], -91)
        vis = f(t[6]) if f(t[6]) is not None else f(t[5])
        if lon is None or lat is None or vis is None: continue
        ww = f(t[7]) if f(t[7]) is not None else f(t[8])
        rows.append([round(lon, 4), round(lat, 4), (place(t[1], *names) or [0, 0, "지점 " + t[1]])[2], round(vis / 1000, 1), ww_ko(ww), ww, epoch(t[0]), t[1]])
    return table(VIS_COLS, rows, note=odd(text, rows))


CLOUD_COLS = ["lon", "lat", "name", "ca", "ch", "chm", "cht", "ts", "stn"]
def parse_cloud(text, *names):
    """운고·운량(매분, 전 지점): TM, STN, LON, LAT, CH_LOW, CH_MID, CH_TOP, CA_TOT"""
    rows = []
    for c in by_comma(text):
        if len(c) < 8: continue
        lon, lat = f(c[2], -181), f(c[3], -91)
        if lon is None or lat is None: continue
        rows.append([round(lon, 4), round(lat, 4), (place(c[1], *names) or [0, 0, "지점 " + c[1]])[2], f(c[7]), f(c[4]), f(c[5]), f(c[6]), epoch(c[0]), c[1]])
    return table(CLOUD_COLS, rows, note=odd(text, rows))


ROAD_COLS = ["lon", "lat", "name", "road", "sfs", "tr", "ta", "vs", "hm", "rn", "sd", "ws", "wd", "ts", "stn"]
def parse_road(text):
    """도로기상관측(매분, 전 지점): TM,STN_ID,STN_KO,ROAD_NM,STN_SP,LAT,LON,HT,SFS,TR1,VS,HM,RN_DAY,SD,TA,WD1,WS1,… 그 시각의 자료가 없는 지점(TM=0)은 뺀다"""
    rows = []
    for c in by_comma(text):
        if len(c) < 17 or len(c[0]) < 12: continue
        lat, lon = f(c[5], -91), f(c[6], -181)
        if lon is None or lat is None: continue
        vs = f(c[10])
        rows.append([lon, lat, c[2], c[3], f(c[8]), temp(c[9]), temp(c[14]), None if vs is None else round(vs / 1000, 1), f(c[11]), f(c[12]), f(c[13]), f(c[16]), f(c[15]), epoch(c[0]), c[1]])
    return table(ROAD_COLS, rows, note=odd(text, rows))


LGT_COLS = ["lon", "lat", "name", "ka", "amp", "kind", "ts"]
def parse_lgt(text, limit=6000):
    """낙뢰: 번호 날짜 시각(+09:00) ns 좌표(WKB) 경도 위도 고도 세기(kA) 오차 종류(1 대지, 2 구름) …"""
    rows = []
    for t in by_space(text):
        if len(t) < 11: continue
        lon, lat, ka = f(t[5], -181), f(t[6], -91), f(t[8], -9000)
        if lon is None or lat is None: continue
        try: ts = int(datetime.strptime(t[1] + " " + t[2][:8], "%Y-%m-%d %H:%M:%S").replace(tzinfo=KST).timestamp())
        except ValueError: ts = 0
        kind = {"1": "대지 방전", "2": "구름 방전"}.get(t[10], t[10])
        rows.append([lon, lat, f"낙뢰 {ka if ka is not None else '?'}kA", ka, None if ka is None else abs(ka), kind, ts])
    return table(LGT_COLS, rows[-limit:], shown=len(rows), note="")


EQK_COLS = ["lon", "lat", "name", "mag", "int", "kind", "rem", "ts"]
RE_SHAKE = re.compile(r"^(최대진도\s*)?[ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩIVX]+(\(.*\))?$")
def parse_eqk(text):
    """지진 목록: TP TM_FC SEQ TM_EQK MT LAT LON LOC,INT,REM,COR  (TP 3 국내 지진 통보, 2 국외 지진 정보)"""
    rows, records, held = [], [], ""
    for l in data_lines(text):  # 참고사항 안에서 줄이 바뀌기도 한다: '='로 끝날 때까지가 한 건
        held = (held + " " + l.strip()).strip()
        if held.endswith("="): records.append(re.sub(r",\s*=$", "", held)); held = ""
    for rec in records:
        head, _, rest = rec.partition(",")
        t = head.split(None, 7)
        if len(t) < 8: continue
        lat, lon = f(t[5], -91), f(t[6], -181)
        if lon is None or lat is None: continue
        cells, shake = [c.strip() for c in rest.rsplit(",", 1)[0].split(",")], []  # 진도, 참고사항 (맨 끝의 수정사항은 뗀다). 진도 칸 안에도 쉼표가 있다: '최대진도 Ⅳ(충남),Ⅲ(전북)'
        while cells and RE_SHAKE.match(cells[0]): shake.append(cells.pop(0))
        rows.append([lon, lat, t[7].strip(), f(t[4]), ", ".join(shake), {"3": "국내", "2": "국외"}.get(t[0], t[0]), ", ".join(c for c in cells if c)[:240], epoch(t[3], KST, "%Y%m%d%H%M")])
    rows.sort(key=lambda r: -r[-1])
    return table(EQK_COLS, rows, note="")


TYP_COLS = ["lon", "lat", "name", "kind", "ps", "ws", "rad15", "rad25", "dir", "sp", "loc", "ts", "typ"]
def parse_typ(text, names=None):
    """태풍 정보+예측: FT YY TYP SEQ TMD TYP_TM FT_TM LAT LON DIR SP PS WS RAD15 RAD25 RAD ED15 ER15 LOC… (FT 0 분석, 1 예측. 시각은 UTC)
    → (점 표, 길 GeoJSON). 길은 태풍마다 지나온 길(분석)과 앞으로의 길(가장 새 분석에서 예측들로) 두 줄"""
    names, rows, tracks = names or {}, [], {}
    for l in data_lines(text):
        t = l.split(None, 18)
        if len(t) < 18: continue
        lat, lon = f(t[7], -91), f(t[8], -181)
        if lon is None or lat is None: continue
        fore, typ = t[0] == "1", f"{t[1]}-{t[2]}"
        title = names.get(typ) or f"제{t[2]}호 태풍"
        loc = re.split(r"\s{2,}", t[18].strip())[0] if len(t) > 18 else ""
        ts = epoch(t[6], timezone.utc)
        rows.append([lon, lat, f"{title} {'예측 +' + t[4] + '시간' if fore else '분석'}", "예측" if fore else "분석", f(t[11]), f(t[12]), f(t[13]), f(t[14]), t[9], f(t[10]), loc, ts, title])
        tracks.setdefault(typ, {"title": title, "past": [], "next": []})["next" if fore else "past"].append((ts, [lon, lat]))
    feats = []
    for tr in tracks.values():
        past, nxt = [p for _, p in sorted(tr["past"])], [p for _, p in sorted(tr["next"])]
        if len(past) > 1: feats.append({"type": "Feature", "properties": {"name": tr["title"] + " 지나온 길", "kind": "분석"}, "geometry": {"type": "LineString", "coordinates": past}})
        if nxt and past: feats.append({"type": "Feature", "properties": {"name": tr["title"] + " 예상 진로", "kind": "예측"}, "geometry": {"type": "LineString", "coordinates": past[-1:] + nxt}})
    return table(TYP_COLS, rows, note=""), {"type": "FeatureCollection", "features": feats}


def parse_typ_names(text):
    """태풍 목록: YY SEQ NOW EFF TM_ST TM_ED 이름 영문 … → {'연도-번호': '제N호 태풍 이름'}"""
    out = {}
    for t in by_space(text):
        if len(t) >= 7 and t[0].isdigit() and t[1].isdigit(): out[f"{t[0]}-{t[1]}"] = f"제{t[1]}호 태풍 {t[6]}"
    return out


AMOS_COLS = ["lon", "lat", "name", "vis", "rvr", "ch", "ta", "td", "hm", "ps", "ws", "wd", "to", "gst", "rn", "ts", "stn"]
def parse_amos(text, air):
    """공항기상관측(AMOS) 매분: STN TM L_VIS R_VIS L_RVR R_RVR CH_MIN TA TD HM PS PA RN - - WD02×3 WS02×3 WD10×3 WS10×3 (기온·기압·바람·강수는 0.1 단위, 없음은 -99999). 공항마다 가장 새 줄만"""
    last = {}
    tenth = lambda x, low=-0.5: None if f(x, low) is None else round(f(x, low) / 10, 1)
    for t in by_space(text):
        if len(t) < 27: continue
        at = air.get(t[0])
        if not at or (t[0] in last and last[t[0]][0] >= t[1]): continue
        vis = [v for v in (f(t[2]), f(t[3])) if v is not None]
        rvr = [v for v in (f(t[4]), f(t[5])) if v is not None]
        wd = f(t[21])
        last[t[0]] = (t[1], [at[0], at[1], at[2], min(vis) if vis else None, min(rvr) if rvr else None, f(t[6]), tenth(t[7], -900), tenth(t[8], -900), f(t[9]), tenth(t[10]), tenth(t[24]), wd, turn(wd), tenth(t[25]), tenth(t[12]), epoch(t[1]), t[0]])
    rows = [v[1] for v in last.values()]
    return table(AMOS_COLS, rows, note=odd(text, rows))


AMDAR_COLS = ["lon", "lat", "name", "ht", "ta", "ws", "wd", "to", "phase", "ts"]
def parse_amdar(text):
    """항공기 관측(AMDAR): TM(UTC), LON, LAT, HT(m), TA, WD, WS(노트), -, -, ST, RL, 출발, 도착"""
    rows = []
    for c in by_comma(text):
        if len(c) < 7: continue
        lon, lat = f(c[1], -181), f(c[2], -91)
        if lon is None or lat is None: continue
        wd, ws, ht = f(c[5]), f(c[6]), f(c[3], -1000)
        route = "→".join(x for x in (c[11] if len(c) > 11 else "", c[12] if len(c) > 12 else "") if x and x != "NULL")
        rows.append([lon, lat, f"{route or '항공기 관측'} {int(ht) if ht is not None else '?'}m", ht, temp(c[4]), None if ws is None else round(ws * 0.5144, 1), wd, turn(wd),
                     {"A": "상승", "D": "하강", "E": "수평 이동"}.get(c[9] if len(c) > 9 else "", c[9] if len(c) > 9 else ""), epoch(c[0], timezone.utc)])
    return table(AMDAR_COLS, rows[-4000:], note=odd(text, rows))


LEVELS = (850, 700, 500, 300, 200, 100)
UPPER_COLS = ["lon", "lat", "name", "t850", "t700", "t500", "t300", "t200", "t100", "ws850", "ws500", "ws300", "ws200", "wd300", "to", "top", "ts", "stn"]
def parse_upper(text, upp):
    """고층(레윈존데): TM STN PA GH TA TD WD WS FLAG → 지점마다 표준 기압면(850~100hPa)의 기온·바람과 가장 높이 올라간 기압면"""
    by = {}
    for t in by_space(text):
        if len(t) < 8: continue
        pa = f(t[2])
        if pa is None: continue
        s = by.setdefault(t[1], {"tm": t[0], "top": pa, "lv": {}})
        s["top"] = min(s["top"], pa)
        lv = round(pa)
        if lv in LEVELS and abs(pa - lv) < 0.05: s["lv"][lv] = (f(t[4], -900), f(t[6]), f(t[7]))
    rows = []
    for stn, s in by.items():
        at = upp.get(stn) or upp.get(stn[-3:]) or upp.get(str(int(stn) % 1000) if stn.isdigit() else "")
        if not at: continue
        g = lambda lv, i: (s["lv"].get(lv) or (None, None, None))[i]
        rows.append([at[0], at[1], at[2]] + [g(lv, 0) for lv in LEVELS] + [g(850, 2), g(500, 2), g(300, 2), g(200, 2), g(300, 1), turn(g(300, 1)), s["top"], epoch(s["tm"], timezone.utc), stn])
    return table(UPPER_COLS, rows, note=odd(text, rows))


HEIGHTS = (500, 1500, 3000, 5000)
WPF_COLS = ["lon", "lat", "name", "ws05", "wd05", "ws15", "wd15", "ws30", "wd30", "ws50", "wd50", "to", "ts", "stn"]
def parse_wpf(text, wpf):
    """연직바람관측(윈드프로파일러): TM STN HT WD WS U V W QC → 지점마다 0.5·1.5·3·5km에 가장 가까운 높이의 바람"""
    by = {}
    for t in by_space(text):
        if len(t) < 5: continue
        ht, wd, ws = f(t[2]), f(t[3]), f(t[4])
        if ht is None or ws is None or wd is None: continue
        s = by.setdefault(t[1], {"tm": t[0], "best": {}})
        for h in HEIGHTS:
            gap = abs(ht - h)
            if gap <= 300 and (h not in s["best"] or gap < s["best"][h][0]): s["best"][h] = (gap, round(ws, 1), round(wd))
    rows = []
    for stn, s in by.items():
        at = wpf.get(stn)
        if not at: continue
        vals = []
        for h in HEIGHTS: vals += list((s["best"].get(h) or (0, None, None))[1:])
        rows.append([at[0], at[1], at[2]] + vals + [turn(vals[3]), epoch(s["tm"], timezone.utc), stn])
    return table(WPF_COLS, rows, note=odd(text, rows))


PM_COLS = ["lon", "lat", "name", "pm10", "ts", "stn"]
def parse_pm10(text, *names):
    """황사(PM10) 관측: TM, STN, PM10, FLAG, MQC. 지점마다 가장 새 값. 좌표는 지상 관측 지점 표에서 (황사 지점 표는 따로 활용신청이 필요하다)"""
    last, miss = {}, 0
    for c in by_comma(text):
        if len(c) < 3: continue
        v = f(c[2])
        if v is None or (c[1] in last and last[c[1]][0] >= c[0]): continue
        last[c[1]] = (c[0], v)
    rows = []
    for stn, (tm, v) in last.items():
        at = place(stn, *names)
        if not at: miss += 1; continue
        rows.append([at[0], at[1], at[2], v, epoch(tm), stn])
    return table(PM_COLS, rows, miss=miss or None, note=odd(text, rows))


UV_COLS = ["lon", "lat", "name", "uv", "uva", "ts", "stn"]
def parse_uv(text, uv, *names):
    """자외선: TM STN UVB UVA EUV 자외선B지수 자외선A지수 내부온도×2"""
    rows = []
    for t in by_space(text):
        if len(t) < 7 or not t[0].isdigit(): continue
        at = place(t[1], uv, *names)
        if not at: continue
        rows.append([at[0], at[1], at[2], f(t[5]), f(t[6]), epoch(t[0]), t[1]])
    return table(UV_COLS, rows, note=odd(text, rows))


NKO_COLS = ["lon", "lat", "name", "ta", "hm", "ws", "wd", "to", "rn", "vv", "ca", "ps", "ts", "stn"]
def parse_nko(text, nko):
    """북한 기상관측(세계기상통신망으로 들어오는 것): TM STN TA TA_MIN TA_MAX RN WD WS TD HM WC VV CA_TOT CA_MID CT PA PS. 풍향은 10도 단위"""
    rows = []
    for t in by_space(text):
        if len(t) < 17: continue
        at = nko.get(t[1]) or nko.get(str(int(t[1]) % 1000) if t[1].isdigit() else "")
        if not at: continue
        wd = f(t[6])
        wd = None if wd is None else wd * 10
        rows.append([at[0], at[1], at[2], temp(t[2]), f(t[9]), f(t[7]), wd, turn(wd), f(t[5]), f(t[11]), f(t[12]), f(t[16]), epoch(t[0]), t[1]])
    return table(NKO_COLS, rows, note=odd(text, rows))


# ---------------------------------------------------------------- 레이어: 받기 (붙잡는 시간은 자료가 새로 나오는 주기에 맞춘다. 화면이 그 레이어를 볼 때만 불린다)
T01, CGI = "/api/typ01/url/", "/api/typ01/cgi-bin/url/"
BAD = {}  # 레이어 이름 -> (시각, 오류 글). 받다가 실패하면 5분 동안은 기상청을 다시 부르지 않는다 (화면은 30초마다 다시 묻는다: 고장 난 주소 하나가 호출을 태우지 않게)
def guarded(name, ttl, make):
    def run():
        bad = BAD.get(name)
        if bad and time.time() - bad[0] < 300: raise KmaError(bad[1])
        try: return make()
        except KmaError as e:
            BAD[name] = (time.time(), str(e))
            raise
    return cached("kma:" + name, ttl, run)


def layer(name, ttl, make, cols):
    def live(q):
        if not conf("kma_key"): return table(cols, [], need="kma_key")
        return guarded(name, ttl, make)
    return live


def make_aws(): return parse_aws(hub_text(CGI + "nph-aws2_min", {"stn": "0", "disp": "1", "help": "0"}, "aws"), stations("AWS"), stations("SFC"))
def make_asos(): return parse_asos(hub_text(T01 + "kma_sfctm2.php", {"tm": ymd(kst_now(8, 60)), "stn": "0", "help": "0"}, "asos"), stations("SFC"))
def make_sea(): return parse_sea(hub_text(T01 + "sea_obs.php", {"stn": "0", "help": "0"}, "sea"))
def make_kship():
    """정시를 기준으로 그 앞 한 시간의 자료를 준다 (분 단위 시각을 주면 비어 온다). 이번 정시 것이 아직 없으면 그 앞 정시 것"""
    for back in (0, 60):
        body = parse_kship(hub_text(T01 + "kma_kship.php", {"tm": ymd(kst_now(back, 60)), "stn": "0", "help": "0"}, "kship"))
        if body["rows"]: return body
    return body
def make_gts_ship(): return parse_gts_ship(hub_text(T01 + "gts_ship.php", {"tm": ymd(utc_now(20, 60)), "dtm": "1", "help": "0"}, "gts_ship", cap=6_000_000))
def make_gts_buoy(): return parse_gts_buoy(hub_text(T01 + "gts_buoy.php", {"tm": ymd(utc_now(20, 60)), "dtm": "1", "stn": "", "help": "0"}, "gts_buoy", cap=6_000_000))
def make_vis(): return parse_vis(hub_text(CGI + "nph-aws2_min_vis", {"tm2": ymd(kst_now(3)), "stn": "0", "disp": "0", "help": "0"}, "vis"), stations("AWS"), stations("SFC"))
def make_cloud(): return parse_cloud(hub_text(CGI + "nph-aws2_min_cloud", {"tm2": ymd(kst_now(3)), "stn": "0", "disp": "0", "help": "0"}, "cloud"), stations("AWS"), stations("SFC"))
def make_road(): return parse_road(hub_text(T01 + "road_stn_obs.php", {"mode": "3", "tm1": ymd(kst_now(10, 10)), "var": "2", "disp": "1", "help": "0"}, "road"))
def make_lgt(): return parse_lgt(hub_text(T01 + "lgt_kma_nx1.php", {"tm1": ymd(kst_now(60)), "tm2": ymd(kst_now()), "help": "0"}, "lgt"))
def make_eqk(): return parse_eqk(hub_text(T01 + "eqk_list.php", {"tm1": ymd(kst_now(30 * 1440)), "tm2": ymd(kst_now()), "disp": "0", "help": "0"}, "eqk"))
def make_amos(): return parse_amos(hub_text(T01 + "amos.php", {"dtm": "3", "stn": "", "help": "0"}, "amos"), stations("AIR"))
def make_amdar(): return parse_amdar(hub_text(T01 + "amdar_kma.php", {"tm1": ymd(utc_now(720, 60)), "tm2": ymd(utc_now(-60, 60)), "st": "", "help": "0"}, "amdar"))  # 정시로 끊어 묻는다: 12시간 앞 정시 ~ 다음 정시 (밤에는 뜨고 내리는 항공기가 없어 3시간으로는 비어 온다)
def make_wpf(): return parse_wpf(hub_text(T01 + "kma_wpf.php", {"tm": ymd(utc_now(15, 60)), "stn": "0", "mode": "L", "help": "0"}, "wpf"), stations("WPF"))
def make_pm10(): return parse_pm10(hub_text(T01 + "kma_pm10.php", {"tm1": ymd(kst_now(40)), "tm2": ymd(kst_now())}, "pm10"), stations("SFC"), stations("AWS"))
def make_uv(): return parse_uv(hub_text(T01 + "kma_sfctm_uv.php", {"tm": ymd(kst_now(10, 60)), "stn": "0", "help": "0"}, "uv"), stations("UV"), stations("SFC"), stations("AWS"))
def make_nko():
    t = kst_now(50, 60)
    return parse_nko(hub_text(T01 + "nko_sfctm.php", {"tm": ymd(t.replace(hour=t.hour - t.hour % 3)), "stn": "", "help": "0"}, "nko"), stations("NKO"))


def make_upper():
    """레윈존데는 하루 두 번(00·12 UTC) 띄운다. 가장 새 회차를 받고, 아직 안 들어왔으면 그 앞 회차를 받는다"""
    t = utc_now(150, 60)
    t = t.replace(hour=t.hour - t.hour % 12)
    upp = stations("UPP")
    for back in (0, 12):
        body = parse_upper(hub_text(T01 + "upp_temp.php", {"tm": ymd(t - timedelta(hours=back)), "stn": "0", "pa": "0", "help": "0"}, "upper"), upp)
        if body["rows"]: return body
    return body


def make_typ():
    """지금 살아 있는 태풍의 지나온 길과 예측 (지난 12시간 안에 발표된 것). 이름은 올해 태풍 목록에서"""
    names = cached("kma:typ_names", 21600, lambda: parse_typ_names(hub_text(T01 + "typ_lst.php", {"YY": str(utc_now().year), "disp": "0", "help": "0"}, "typ")))
    points, track = parse_typ(hub_text(T01 + "typ_now.php", {"tm": ymd(utc_now()), "mode": "1", "disp": "0", "help": "0"}, "typ"), names)
    return {"points": points, "track": track}


def live_typ(q):
    if not conf("kma_key"): return table(TYP_COLS, [], need="kma_key")
    return guarded("typ", 1800, make_typ)["points"]
def live_typ_track(q):
    if not conf("kma_key"): return {"type": "FeatureCollection", "features": [], "need": "kma_key"}
    return guarded("typ", 1800, make_typ)["track"]


LIVE = {"kma_aws": layer("aws", 180, make_aws, AWS_COLS), "kma_asos": layer("asos", 1800, make_asos, ASOS_COLS), "kma_sea": layer("sea", 900, make_sea, SEA_COLS), "kma_kship": layer("kship", 600, make_kship, KSHIP_COLS),
        "kma_gts_ship": layer("gts_ship", 3600, make_gts_ship, GSHIP_COLS), "kma_gts_buoy": layer("gts_buoy", 3600, make_gts_buoy, GBUOY_COLS), "kma_vis": layer("vis", 300, make_vis, VIS_COLS),
        "kma_cloud": layer("cloud", 600, make_cloud, CLOUD_COLS), "kma_road": layer("road", 600, make_road, ROAD_COLS), "kma_lgt": layer("lgt", 180, make_lgt, LGT_COLS), "kma_eqk": layer("eqk", 300, make_eqk, EQK_COLS),
        "kma_amos": layer("amos", 300, make_amos, AMOS_COLS), "kma_amdar": layer("amdar", 900, make_amdar, AMDAR_COLS), "kma_upper": layer("upper", 21600, make_upper, UPPER_COLS), "kma_wpf": layer("wpf", 1800, make_wpf, WPF_COLS),
        "kma_pm10": layer("pm10", 600, make_pm10, PM_COLS), "kma_uv": layer("uv", 1800, make_uv, UV_COLS), "kma_nko": layer("nko", 3600, make_nko, NKO_COLS), "kma_typ": live_typ, "kma_typ_track": live_typ_track}


# ---------------------------------------------------------------- 5. 자료실: 목록에 있는 API를 대신 불러 준다
RE_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,39}$")
RE_VALUE = re.compile(r"^[0-9A-Za-z가-힣_.,:+\-/ ]{0,80}$")
DENY = {"authkey", "servicekey"}
CAPS = {"text": 3_000_000, "json": 3_000_000, "xml": 2_000_000, "image": 12_000_000, "imgurl": 12_000_000, "file": 40_000_000}
CAT = {"at": 0.0, "mtime": 0.0, "items": {}, "list": []}
LAB_MEM, LAB_LOCK = {}, threading.Lock()  # 방금 받은 응답을 2분 동안 (같은 것을 두 번 부르지 않게: 표로 보고 → 그림으로 다시 볼 때)


# kma_catalog.json의 API 목록 및 요청·응답 명세 출처는 기상청 API허브입니다.
# https://apihub.kma.go.kr/
def catalog():
    try: mtime = os.path.getmtime(CATALOG_FILE)
    except OSError: raise HTTPException(status_code=404, detail="kma_catalog.json이 없습니다")
    if mtime != CAT["mtime"]:
        with open(CATALOG_FILE, "r", encoding="utf-8") as fh: body = json.load(fh)
        CAT.update(mtime=mtime, items={i["id"]: i for i in body["items"]}, list=[[i["id"], i["cat"], i["sub"], i["group"], i["name"], i["kind"], i["path"].rsplit("/", 1)[-1]] for i in body["items"]])
    return CAT


def allowed_params(item):
    names = [k for k in item.get("sample", {})]
    for p in item.get("params", []):
        if p and p[0] not in names: names.append(p[0])
    return [n for n in names if RE_NAME.match(n) and n.lower() not in DENY]


def guess_table(text, limit=3000):
    """글 응답을 표로 짐작해 본다: 자료 줄은 쉼표(있으면)나 빈칸으로 나누고, 열 이름은 자료 바로 위의 '#' 줄 가운데 영문 이름이 가장 많은 줄"""
    lines = text.splitlines()
    data = [l for l in lines if l.strip() and not l.lstrip().startswith("#")]
    if not data: return None
    comma = sum(1 for l in data[:50] if l.count(",") >= 2) > len(data[:50]) / 2
    def cut(l):
        cells = [c.strip() for c in l.split(",")] if comma else l.split()
        while cells and cells[-1] in ("", "="): cells.pop()
        return cells
    rows = [cut(l) for l in data[:limit]]
    width = max(len(r) for r in rows)
    if width < 2: return None
    heads = []
    for l in lines:
        if l.lstrip().startswith("#"): heads.append(l)
        elif l.strip(): break
    best, score = [], 0
    for h in heads[-6:]:
        raw = h.lstrip().lstrip("#")
        cells = [c.strip(" -") for c in (raw.split(",") if raw.count(",") >= 2 else raw.split())]
        cells = [c for c in cells if c]
        s = sum(1 for c in cells if re.match(r"^[A-Za-z][\w.()\-/]*$", c))
        if s > score and s >= 2: best, score = cells, s
    return {"head": best, "rows": rows, "more": len(data) > limit, "lines": len(data)}


@router.get("/usage")
def get_usage(): return usage()


@router.get("/catalog")
def get_catalog():
    """자료실의 API 목록 (한 줄: 번호, 분류, 하위 분류, 묶음, 이름, 응답 종류, 주소 끝). 사용량도 같이"""
    return {"items": catalog()["list"], "usage": usage()}


@router.get("/item/{item_id}")
def get_item(item_id: str):
    item = catalog()["items"].get(item_id)
    if not item: raise HTTPException(status_code=404, detail="없는 API")
    names = allowed_params(item)
    notes = {p[0]: [p[1], p[2]] for p in item.get("params", []) if p and p[0] in names}
    return {"id": item["id"], "cat": item["cat"], "sub": item["sub"], "group": item["group"], "name": item["name"], "kind": item["kind"], "path": item["path"],
            "params": [[n, item.get("sample", {}).get(n, ""), *(notes.get(n) or ["", ""])] for n in names], "outputs": item.get("outputs", []),
            "now": {"kst": ymd(kst_now()), "utc": ymd(utc_now())}}


@router.get("/call/{item_id}")
def get_call(item_id: str, request: Request):
    """목록의 API 하나를 부른다. 인자는 그 API의 안내에 있는 이름만, 값은 글자·숫자·몇 가지 기호만 받는다. _as=img|file 이면 받은 것을 그대로(그림·파일) 내준다"""
    item = catalog()["items"].get(item_id)
    if not item: raise HTTPException(status_code=404, detail="없는 API")
    q, names = dict(request.query_params), allowed_params(item)
    raw_as = q.get("_as", "")
    params = {k: v for k, v in q.items() if k in names and RE_VALUE.match(v)}
    skipped = sorted(k for k in q if k not in params and k != "_as")
    kind = item["kind"]
    if kind == "file" and raw_as != "file": return {"kind": "file", "note": "파일을 내려받는 API입니다. '파일 받기'를 누르면 40MB까지 받습니다 (받은 크기만큼 하루 용량에서 나갑니다)."}
    memo = item_id + "?" + "&".join(f"{k}={params[k]}" for k in sorted(params))
    with LAB_LOCK:
        for k in [k for k, v in LAB_MEM.items() if time.time() - v[0] > 120]: del LAB_MEM[k]
        hit = LAB_MEM.get(memo)
    if hit: body, ctype, cut = hit[1], hit[2], hit[3]
    else:
        try: body, ctype, cut = hub(item["path"], params, "자료실", lab=True, cap=CAPS.get(kind, 3_000_000), timeout=60)
        except KmaError as e:
            if raw_as: raise HTTPException(status_code=502, detail=str(e))
            return {"kind": "error", "note": str(e), "usage": usage()}
        if len(body) <= 12_000_000:
            with LAB_LOCK:
                LAB_MEM[memo] = (time.time(), body, ctype, cut)
                while len(LAB_MEM) > 6: LAB_MEM.pop(next(iter(LAB_MEM)))
    base = ctype.split(";")[0].strip().lower()
    is_image = base.startswith("image/")
    if raw_as == "img":
        if not is_image: raise HTTPException(status_code=502, detail="그림이 아닙니다")
        return Response(body, media_type=base, headers={"Cache-Control": "private, max-age=60"})
    if raw_as == "file":
        if cut: raise HTTPException(status_code=502, detail="파일이 40MB보다 큽니다. 인자를 좁혀 주세요")
        name = re.sub(r"[^\w.-]", "_", item["path"].rsplit("/", 1)[-1])[:40] or "kma"
        return Response(body, media_type=base or "application/octet-stream", headers={"Content-Disposition": f'attachment; filename="{item_id}_{name}"', "Cache-Control": "no-store"})
    out = {"bytes": len(body), "cut": cut, "type": base, "skipped": skipped, "usage": usage()}
    if is_image: return {**out, "kind": "image"}
    if b"\0" in body[:2000] or base in ("application/octet-stream", "application/x-gzip", "application/zip"): return {**out, "kind": "file", "note": "글이 아닌 자료(이진 파일)입니다. '파일 받기'로 받으세요."}
    text = text_of(body).replace(conf("kma_key") or "\0", "…")
    if text.lstrip()[:1] in "{[" and len(text) < 2_500_000:
        try: return {**out, "kind": "json", "data": json.loads(text)}
        except ValueError: pass
    return {**out, "kind": "text", "text": text[:400_000], "table": None if text.lstrip()[:1] == "<" else guess_table(text)}


# ---------------------------------------------------------------- 6. 지진해일 특보·정보 (기상청 공식 발표)
# 쓰는 곳: 대한민국 탭 '지진·쓰나미' 맨 앞 레이어(live/kma_tsunami) · 한국 탭 쓰나미 알림 띠(/kma/tsunami — atlas_quake.js) · 지진 알림(quake_alerts)
#          · 조위계 쓰나미 근거(tsunami_gate — 공식 발표가 먼저).
# 자료: 지진/화산 › 지진해일정보 › '최근 발표 정보'(마지막으로 발표된 한 건) — typ09 urlTsnmList.do?orderTy=xml&orderCm=L.
#   실제 응답으로 꼴을 확인했다: <alert><tsunam><info> 안에 msgKo 정보 종류 · flagLocal 국내 지진인가(Y/N) · tmIssue 발표 시각 · eqkTm 지진 발생 시각 · eqkMag 규모
#   · eqkDepth 깊이 · eqkLoc 발생 위치 · eqkLat·eqkLon · wrnHighLoc 경보 지역 · wrnLowLoc 주의보 지역 · relHighLoc 경보 해제 지역 · relLowLoc 주의보 해제 지역 (빈 칸은 '-').
#   발표가 하나도 없으면 <info> 안에 '등록된 내용이 없습니다.' 글만 온다.
#   같은 주소의 기간 조회(frDate·laDate)는 2010년~오늘을 한 번에 물었을 때 2024 발표가 있는데도 '등록된 내용이 없습니다'가 와서(기간 제한 때문인지는 모름) 쓰지 않는다.
#   통보문(typ02 EqkInfoService/getTsunamiMsg, JSON — 해당 지역·내용·당부 글)은 오늘 기준 3일 전까지만 물을 수 있다(더 앞은 resultCode 99).
#   → 24시간 안의 발표가 있을 때만 5분마다 덧붙인다(평소에는 부르지 않는다). 통보문이 차 있는 실제 꼴은 아직 못 봤다 — 공개 안내의 칸 이름대로 너그럽게 읽는다.
# 주기 60초: 지진 목록(quake_alerts.kma_quakes)과 같은 박자라 지진과 지진해일 발표가 같은 늦음으로 뜬다. 하루 많아야 1,440건(하루 한도 20,000건의 7%).
#   일본 쪽에서 난 동해 지진해일은 1시간 20분~1시간 40분 뒤 동해안에 닿았다(1983·1993) — 1분 늦음은 작고, 30초로 줄이면 호출이 두 배인데 얻는 것이 적다.
#   부를 때만 받는다(상시 작업 없음): 지진 알림(atlas_alert.js)이 15초마다 /quake/alerts 를 부르므로 터미널이 어느 탭에든 열려 있으면 60초마다 받는다.
#   받는 일은 그때마다 뒤에서(스레드 하나) 한다 — 부른 쪽(지진 알림·알림 띠·조위계 근거)은 기다리지 않고 받아 둔 것을 쓴다(기상청이 늦어도 같이 늦지 않게).
#   못 받으면(기상청은 가끔 504 를 준다) 받아 둔 것을 그대로 쓰고 오류만 적어 둔 채 60초 뒤에 다시 묻는다(다른 레이어처럼 5분 쉬지 않는다).
# 발효 중인 경보·주의보는 해제 발표가 올 때까지(발표 뒤 24시간 안) 붙잡아 둔다(TSU['hold']): 기상청은 지진해일 관측정보를 높이 변동에 따라 주기적으로
#   (상승기 1시간·하강기 3시간 간격 — 기상청 2025 안내) 내므로, '최근 발표' 한 건만 보면 발효 중인 경보가 뒤에 올라온 정보로 덮여 보일 수 있다.
#   붙잡아 둔 동안 그 뒤의 정보는 later 로 따로 준다. 서버를 다시 켜면 붙잡아 둔 것은 잊는다(그때는 최근 발표만).
TSU_LATEST =("/api/typ09/url/tsnm/urlTsnmList.do", {"orderTy": "xml", "orderCm": "L"})
TSU_MSG = "/api/typ02/openApi/EqkInfoService/getTsunamiMsg"
TSU_EVERY, TSU_MSG_EVERY = 60, 300  # 초: 최근 발표 · 통보문(24시간 안의 발표가 있을 때만)
TSU_MSG_GAP = 180  # 초: 통보문은 발표 시각이 이만큼 안으로 같은 것만 붙인다(최근 발표는 초까지, 통보문은 분까지 적힌다) — 통보문이 늦게 올라와도 앞 발표의 글이 새 발표에 붙지 않게
TSU_WINDOW_S = 24 * 3600  # 발표 뒤 이만큼은 '지금 발표'로 본다(해제 발표가 오면 그 전에라도 특보는 끝) — 조위계 지진 근거(tsunami_gate.WINDOW_S)와 같은 24시간
TSU_FIELDS = {"msgKo": "msg", "flagLocal": "local", "tmIssue": "issued", "eqkTm": "eq", "eqkMag": "mag", "eqkDepth": "depth", "eqkLoc": "loc", "eqkLat": "lat", "eqkLon": "lon",
              "wrnHighLoc": "warn", "wrnLowLoc": "adv", "relHighLoc": "warn_off", "relLowLoc": "adv_off"}
TSU_KO = {3: "지진해일경보", 2: "지진해일주의보", 1: "지진해일정보", 0: "지진해일특보 해제"}  # 단계 → 이름 (레이어 색·사건 목록 이름표가 이 이름을 쓴다)
TSU_CAT = (("warn", 3, "경보"), ("adv", 2, "주의보"), ("warn_off", 0, "경보 해제"), ("adv_off", 0, "주의보 해제"))  # 지역 칸 → (단계, 표지 글)
TSU_BOX = (117.0, 28.0, 139.5, 43.5)  # 대한민국 탭 지도가 갈 수 있는 범위(atlas.js REGIONS) — 진앙이 이 밖이면 자동 확대·알림 자리로 쓰지 않는다
TSU_COAST = (128.3, 34.4, 131.0, 38.7)  # 경보·주의보인데 해안 구역을 못 찾았을 때 볼 곳 — 한국 동해안·남동 해안 (알림 띠 자동 확대의 바탕 범위와 같다)
# 특보는 해안 구역 이름으로 나온다 → 구역 이름의 낱말로 그 해안의 대략 자리에 찍는다(기상청이 경계를 주지 않는다 — 기상특보 레이어와 같은 방식).
# 앞의 것부터 보고 맞은 낱말은 지워, 뒤의 넓은 이름(도 이름)이 또 맞지 않게 한다. 시·군 이름은 쓰지 않는다(강원·경남 둘 다 고성이 있듯 겹친다).
TSU_SHORT = (("강원특별자치도", "강원"), ("강원도", "강원"), ("경상북도", "경북"), ("경상남도", "경남"), ("전라남도", "전남"), ("전북특별자치도", "전북"), ("전라북도", "전북"),
             ("충청남도", "충남"), ("제주특별자치도", "제주"), ("제주도", "제주"), ("부산광역시", "부산"), ("울산광역시", "울산"), ("인천광역시", "인천"), ("경기도", "경기"))
TSU_ZONES = [
    (("울릉",), 130.905, 37.484), (("독도",), 131.866, 37.241), (("서해5도", "백령", "연평"), 124.71, 37.85), (("흑산", "홍도"), 125.43, 34.68), (("거문도",), 127.31, 34.03), (("추자",), 126.30, 33.95),
    (("강원북부",), 128.60, 38.20), (("강원중부",), 128.95, 37.78), (("강원남부",), 129.17, 37.42), (("경북북부",), 129.42, 36.75), (("경북남부",), 129.45, 35.98), (("울산",), 129.42, 35.50),
    (("부산",), 129.10, 35.12), (("경남동부", "거제"), 128.68, 34.88), (("경남서부",), 128.00, 34.85), (("전남동부",), 127.70, 34.75), (("전남서부",), 126.55, 34.45),
    (("제주북부",), 126.53, 33.52), (("제주남부",), 126.56, 33.24), (("제주동부",), 126.88, 33.46), (("제주서부",), 126.24, 33.38),
    (("충남북부",), 126.30, 36.80), (("충남남부",), 126.50, 36.25), (("전북북부",), 126.62, 35.95), (("전북남부",), 126.48, 35.55), (("인천", "경기"), 126.55, 37.38),
    (("강원",), 128.95, 37.78), (("경북",), 129.43, 36.40), (("경남",), 128.40, 34.86), (("전남",), 126.90, 34.55), (("전북",), 126.55, 35.75), (("충남",), 126.35, 36.55), (("제주",), 126.53, 33.38)]
TSU = {"at": 0.0, "ok_at": 0.0, "busy": False, "recs": None, "said": "", "error": "", "msg_at": 0.0, "msg_for": 0, "msgs": [], "msg_error": "", "hold": None}
TSU_LOCK = threading.Lock()
TSU_COLS = ["lon", "lat", "name", "b", "kind", "what", "area", "msg", "loc", "mag", "eq", "ts", "text", "state"]


def tsu_clean(v):
    """칸 글 → 한 줄 (주석·꼬리표를 떼고, '-'·빈 칸은 '')"""
    v = re.sub(r"<!\[CDATA\[(.*?)\]\]>", r"\1", str(v or ""), flags=re.S)
    v = " ".join(html.unescape(re.sub(r"<!--.*?-->|<[^>]+>", " ", v, flags=re.S)).split())
    return "" if v in ("-", "--", "null", "None") else v


def tsu_epoch(text):
    """'2024-01-01 16:35:31' · '202401011635' 같은 한국 시각 → 초 (못 읽으면 0)"""
    d = re.sub(r"\D", "", str(text or ""))
    for n, pattern in ((14, "%Y%m%d%H%M%S"), (12, "%Y%m%d%H%M")):
        if len(d) >= n:
            try: return int(datetime.strptime(d[:n], pattern).replace(tzinfo=KST).timestamp())
            except ValueError: continue
    return 0


def parse_tsunami(text):
    """지진해일정보 XML → (기록 목록 — 새 발표부터, 기록이 없을 때 응답이 한 말). 기록: msg·local·issued(초)·eq(초)·mag·depth·loc·lat·lon·warn·adv·warn_off·adv_off"""
    body, infos = re.sub(r"^\s*<\?xml[^>]*\?>", "", str(text or "")).strip(), []
    try:
        for node in ET.fromstring(body).iter("info"):
            kids = {c.tag: c.text or "" for c in node}
            infos.append(kids or (node.text or ""))
    except ET.ParseError:  # 꼴이 깨진 응답(이스케이프 안 된 & 같은 것)이면 칸 이름으로 뽑는다
        for inner in re.findall(r"<info\b[^>]*>(.*?)</info>", body, re.S):
            kids = {m.group(1): m.group(2) for m in re.finditer(r"<([A-Za-z]\w*)\b[^>]*>(.*?)</\1>", inner, re.S)}
            infos.append(kids or inner)
    recs, said = [], ""
    for x in infos:
        if not isinstance(x, dict):
            said = said or tsu_clean(x)[:140]
            continue
        r = {name: tsu_clean(x.get(tag)) for tag, name in TSU_FIELDS.items()}
        r.update(issued=tsu_epoch(r["issued"]), eq=tsu_epoch(r["eq"]), local=r["local"].upper() == "Y", mag=f(r["mag"]), depth=f(r["depth"]), lat=f(r["lat"], -91), lon=f(r["lon"], -181))
        if r["issued"] or r["msg"]: recs.append(r)
    recs.sort(key=lambda x: -x["issued"])
    if not recs and not said: said = "읽은 자료가 없습니다: " + " ".join(body.split())[:140]
    return recs, said


def tsu_level(r):
    """기록 → 단계: 3 경보 · 2 주의보 · 1 정보 · 0 해제. 경보·주의보 지역 칸을 먼저 보고, 비었으면 해제 지역 칸·정보 종류 이름으로"""
    if r.get("warn"): return 3
    if r.get("adv"): return 2
    msg = r.get("msg") or ""
    if "해제" in msg or r.get("warn_off") or r.get("adv_off"): return 0
    if "경보" in msg: return 3
    if "주의보" in msg: return 2
    return 1


def tsu_places(text):
    """해안 구역 글 → [(맞은 낱말, 경도, 위도)] — 하나도 못 맞추면 빈 목록"""
    s = re.sub(r"\s+", "", str(text or ""))
    for full, short in TSU_SHORT: s = s.replace(full, short)
    out = []
    for keys, lon, lat in TSU_ZONES:
        hit = [k for k in keys if k in s]
        if not hit: continue
        for k in hit: s = s.replace(k, "|")
        out.append((hit[0], lon, lat))
    return out


def tsu_current(r, now=None):
    """이 발표를 '지금 발표'로 보는가: 발표 뒤 24시간 안 (시계가 조금 어긋난 것은 10분까지 봐준다)"""
    if not r or not r.get("issued"): return False
    return -600 <= (now or time.time()) - r["issued"] <= TSU_WINDOW_S


def tsu_when(ts, now=None):
    """발표 시각 글 (한국 시각) — 오늘이면 'HH:MM', 올해면 'MM-DD HH:MM', 그보다 앞이면 'YYYY-MM-DD HH:MM'"""
    if not ts: return ""
    t, n = datetime.fromtimestamp(ts, KST), datetime.fromtimestamp(now or time.time(), KST)
    return t.strftime("%H:%M" if t.date() == n.date() else "%m-%d %H:%M" if t.year == n.year else "%Y-%m-%d %H:%M")


def tsu_items(x):
    """통보문 JSON 안에서 발표 한 건씩(tmFc 칸이 있는 dict)을 모은다 — items.item 이 목록이든 dict 하나든"""
    if isinstance(x, dict): return [x] if "tmFc" in x else [y for v in x.values() for y in tsu_items(v)]
    if isinstance(x, list): return [y for v in x for y in tsu_items(v)]
    return []


def parse_tsunami_msgs(text):
    """통보문 JSON → 새것부터 [{tm, kind, reg, ann, rem, ef, loc, mt}]. 자료 없음(resultCode 03)은 빈 목록, 그 밖의 결과 번호는 KmaError"""
    try: body = json.loads(text)
    except ValueError: raise KmaError("통보문 응답이 JSON 이 아닙니다: " + " ".join(str(text).split())[:80]) from None
    head = ((body.get("response") or {}).get("header") or {}) if isinstance(body, dict) else {}
    code = str(head.get("resultCode") or "")
    if code == "03": return []
    if code not in ("", "00"): raise KmaError(("통보문 " + code + " " + str(head.get("resultMsg") or "")).strip())
    out = [{"tm": tsu_epoch(it.get("tmFc")), "kind": tsu_clean(it.get("fcTp")), "reg": tsu_clean(it.get("reg")), "ann": tsu_clean(it.get("ann")), "rem": tsu_clean(it.get("rem")),
            "ef": tsu_epoch(it.get("tmEf")), "loc": tsu_clean(it.get("loc")), "mt": tsu_clean(it.get("mt"))} for it in tsu_items(body)]
    out.sort(key=lambda m: -m["tm"])
    return out


def tsunami_messages():
    """통보문 (어제·오늘 발표 — 오늘 기준 3일 전까지만 물을 수 있어 넉넉하다). 24시간 안의 발표가 있을 때만 부른다"""
    now = datetime.now(KST)
    params = {"pageNo": "1", "numOfRows": "30", "dataType": "JSON", "fromTmFc": (now - timedelta(days=1)).strftime("%Y%m%d"), "toTmFc": now.strftime("%Y%m%d")}
    return parse_tsunami_msgs(hub_text(TSU_MSG, params, "tsunami_msg", cap=2_000_000))


def tsu_fail(e):
    return time.strftime("%H:%M") + " " + (str(e) if isinstance(e, KmaError) else "받지 못했습니다 (" + type(e).__name__ + ")")


def tsu_hold(recs):
    """새로 받은 최근 발표로 붙잡아 둘 특보를 고친다: 경보·주의보(단계 2 이상)면 그것을 붙잡고, 해제(단계 0)면 놓는다. 정보(단계 1)는 붙잡은 것을 그대로 둔다"""
    r, h = (recs or [None])[0], TSU.get("hold")
    if not r or (h and r["issued"] < h["issued"]): return
    lvl = tsu_level(r)
    if lvl >= 2: TSU["hold"] = dict(r)
    elif lvl == 0: TSU["hold"] = None


def tsunami_refresh():
    """최근 발표 한 건을 받아 TSU 를 고친다. 24시간 안의 발표면 통보문도(5분마다). 예외를 내지 않는다 — 못 받으면 받아 둔 것을 그대로 두고 오류만 적는다"""
    try:
        recs, said = parse_tsunami(hub_text(*TSU_LATEST, tag="tsunami", cap=500_000))
        if recs or "등록된" in said:
            TSU.update(ok_at=time.time(), recs=recs, said=said, error="")
            tsu_hold(recs)
        else: TSU["error"] = time.strftime("%H:%M") + " " + said  # 꼴이 바뀌었거나 엉뚱한 응답 — 받아 둔 것을 그대로 둔다
    except Exception as e: TSU["error"] = tsu_fail(e)
    r, now = (TSU["recs"] or [None])[0], time.time()
    if tsu_current(r, now) and (TSU["msg_for"] != r["issued"] or now - TSU["msg_at"] >= TSU_MSG_EVERY):
        TSU.update(msg_at=now, msg_for=r["issued"])
        try: TSU.update(msgs=tsunami_messages(), msg_error="")
        except Exception as e: TSU["msg_error"] = tsu_fail(e)


def tsunami_state():
    """기상청 지진해일 특보·정보의 지금 상태 (60초 보관). 새로 받는 일은 뒤에서(스레드 하나) 하고 부른 쪽은 기다리지 않는다 — 기상청 호출은 다른 레이어와 한 줄로 서고
    한 번에 40초까지 걸릴 수 있어, 지진 알림(/quake/alerts)·알림 띠(/kma/tsunami)가 그동안 같이 멈추지 않게. 처음 받기 전에는 loading. 열쇠가 없거나 못 받아도 꼴을 갖춘 dict (예외 없음)"""
    if not conf("kma_key"): return tsu_view(need="kma_key")
    go = False
    with TSU_LOCK:
        if not TSU["busy"] and time.time() - TSU["at"] >= TSU_EVERY:
            TSU.update(busy=True, at=time.time()); go = True
    if go:
        try: threading.Thread(target=tsu_run, daemon=True, name="kma_tsunami").start()
        except RuntimeError: tsu_run()  # 스레드를 못 만들면 여기서 받는다
    return tsu_view()


def tsu_run():
    try: tsunami_refresh()
    finally: TSU["busy"] = False


def tsu_view(need=""):
    """지금 상태 → dict (레이어·알림 띠·지진 알림·조위계 근거가 같이 쓴다). rec 은 보이는 발표 — 마지막 발표(오래된 것이어도)이거나, 발효 중인 경보·주의보를
    붙잡아 둔 동안에는 그 특보. later 는 붙잡아 둔 특보 뒤에 올라온 정보. 나머지는 '지금 발표'일 때만 찬다"""
    now = time.time()
    r = None if need else (TSU["recs"] or [None])[0]
    h, later = (None if need else TSU.get("hold")), None
    if h and r and tsu_current(h, now) and tsu_level(r) == 1 and r["issued"] >= h["issued"]:
        later, r = r, h  # 해제 발표 전에 올라온 정보(관측정보 등)는 특보를 덮지 않는다
    cur = tsu_current(r, now)
    lvl = tsu_level(r) if cur else -1
    areas, msg = [], None
    if cur:
        for cat, cl, what in TSU_CAT:
            for word, lon, lat in tsu_places(r.get(cat)):
                areas.append({"cat": cat, "lvl": cl, "what": what, "zone": word, "lon": lon, "lat": lat})
        near = sorted((m for m in TSU["msgs"] if m.get("tm") and abs(m["tm"] - r["issued"]) <= TSU_MSG_GAP), key=lambda m: abs(m["tm"] - r["issued"]))
        msg = near[0] if near else None
    pts = [(a["lon"], a["lat"]) for a in areas if a["lvl"] >= 2] or [(a["lon"], a["lat"]) for a in areas]
    if cur and not pts and r.get("lon") is not None and r.get("lat") is not None and TSU_BOX[0] <= r["lon"] <= TSU_BOX[2] and TSU_BOX[1] <= r["lat"] <= TSU_BOX[3]: pts = [(r["lon"], r["lat"])]
    coast = cur and lvl >= 2 and not areas  # 특보인데 해안 구역을 못 찾음(구역 글 꼴을 모름) → 한국 해안(TSU_COAST)을 가운데로, 확대 범위는 진앙(범위 안이면)까지 같이
    if coast: pts = [TSU_COAST[:2], TSU_COAST[2:]] + pts
    label = (r.get("msg") or TSU_KO[lvl]) if cur else ""
    when = tsu_when(r["issued"], now) if r else ""
    bbox = [round(min(p[0] for p in pts) - 0.4, 3), round(min(p[1] for p in pts) - 0.4, 3), round(max(p[0] for p in pts) + 0.4, 3), round(max(p[1] for p in pts) + 0.4, 3)] if pts else None
    return {"need": need, "loading": TSU["recs"] is None and not TSU["error"] and not need, "error": "" if need else TSU["error"], "at": int(TSU["at"]), "ok_at": int(TSU["ok_at"]),
            "now": int(now), "every": TSU_EVERY, "window_h": TSU_WINDOW_S // 3600, "current": cur, "level": lvl, "kind": TSU_KO.get(lvl, ""), "label": label,
            "issued": r["issued"] if r else 0, "when": when, "official": ("한국 기상청 " + label + " · " + when + " 발표") if cur and lvl >= 1 else "",
            "key": (str(r["issued"]) + ":" + str(lvl)) if cur else "", "rec": dict(r) if r else None, "areas": areas, "bbox": bbox,
            "center": [round((TSU_COAST[0] + TSU_COAST[2]) / 2, 3), round((TSU_COAST[1] + TSU_COAST[3]) / 2, 3)] if coast
            else [round(sum(p[0] for p in pts) / len(pts), 3), round(sum(p[1] for p in pts) / len(pts), 3)] if pts else None,
            "msg": msg, "msg_error": TSU["msg_error"] if cur else "", "said": "" if need else TSU["said"],
            "later": {"msg": later.get("msg") or TSU_KO[1], "issued": later["issued"], "when": tsu_when(later["issued"], now)} if later else None}


def live_tsunami(q):
    """레이어 '지진해일 특보·정보 (한국 기상청)' — 지금 발표의 해안 구역 표지(대략 자리). 해안 구역을 못 찾은 발표는 진앙에. 지금 발표가 없으면 빈 표 (예외를 내지 않는다)"""
    st = tsunami_state()
    if st["need"]: return table(TSU_COLS, [], need=st["need"])
    rows, r, m = [], st["rec"] or {}, st["msg"] or {}
    if st["current"]:
        text = " · ".join(x for x in (m.get("ann") or "", ("당부: " + m["rem"]) if m.get("rem") else "") if x)
        state = st["when"] + " 발표 · " + ("국내 지진" if r.get("local") else "국외 지진") + ((" · 그 뒤 " + st["later"]["when"] + " " + st["later"]["msg"]) if st.get("later") else "") + ((" · 통보문을 못 받음: " + st["msg_error"]) if st["msg_error"] else "") + ((" · 마지막 받기 실패: " + st["error"]) if st["error"] else "")
        tail = [st["label"], r.get("loc") or "", r.get("mag"), r.get("eq") or None, st["issued"], text, state]
        for a in st["areas"]:
            rows.append([a["lon"], a["lat"], TSU_KO[a["lvl"]] + " · " + a["zone"], "해제" if a["lvl"] == 0 else a["what"], TSU_KO[a["lvl"]], a["what"], r.get(a["cat"]) or ""] + tail)
        if not st["areas"] and r.get("lon") is not None and r.get("lat") is not None:
            said = " / ".join(x for x in (r.get("warn"), r.get("adv"), r.get("warn_off"), r.get("adv_off")) if x)
            rows.append([r["lon"], r["lat"], st["label"] + " · " + (r.get("loc") or "진앙"), "정보" if st["level"] == 1 else "진앙", st["kind"], "진앙",
                         "발표에 찍을 수 있는 해안 구역이 없어 진앙에 찍음" + ((" — 기상청 글: " + said) if said else "")] + tail)
    note = "" if rows else "지금 발표 중인 기상청 지진해일 특보·정보가 없습니다" + ((" (마지막 발표 " + tsu_when(st["issued"]) + " " + (r.get("msg") or "") + ")") if r else "")
    return table(TSU_COLS, rows, every=TSU_EVERY, loading=st["loading"] or None, error=st["error"] or None, note=note)


@router.get("/tsunami")
def get_tsunami():
    """기상청 지진해일 특보·정보의 지금 상태 — 대한민국 탭 쓰나미 알림 띠(atlas_quake.js)가 30초마다 부른다"""
    return tsunami_state()


LIVE["kma_tsunami"] = live_tsunami  # 대한민국 탭 '지진·쓰나미' 맨 앞 레이어 (atlas_layers.json 의 kma_tsunami)
