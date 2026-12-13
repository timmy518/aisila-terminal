"""동아시아 해안 조위계 (IOC 해수면 감시) — 쓰나미 의심 감지 (2026-10-27 사용자: IOC 열쇠를 넣었으니 조위계 연결을 이어서).

자료: UNESCO/IOC 해수면 관측소 감시 시설(SLSMF, 벨기에 VLIZ 운영) API v2 — https://api.ioc-sealevelmonitoring.org/v2/doc
  열쇠: settings.json 의 ioc_slsmf_key (요청마다 머리 X-API-KEY — 사용자가 api.php 에서 만든 v2 열쇠).
  관측소 목록 GET /v2/stations?showall=all · 1분 자료 GET /v2/stations/{code}/data?timestart&timestop&includesensors[] (UTC, 단위 m).
관측소: 경도 115~165 · 위도 15~55 안, 1~2분 간격, 심해 부표(DART — jp_tsunami.py 가 NOAA 것을 따로 본다) 제외, 하루 안에 자료가 들어온 곳.
  하루 한 번 목록을 다시 받아 고른다. 2026-10-27: 일본 22(기상청 자료 GTS) · 러시아 15 · 부산 · 사이판 = 39곳.
  대만 45곳은 60분 간격이라 쓰나미를 못 잡아 뺐다. 늦음: 일본 약 7분, 부산 약 12분.
어긋남·기준·판정은 kr_tide.py 와 같다(사용자가 고른 「관측소별 기준」):
  1분 해수면 → 3점 중앙값 → [t-105, t-15]분을 2차식(조석)으로 맞춰 [t-14, t]를 내다본 값과 실제의 차이(cm).
  기준 = 지난 이틀 같은 방법의 '15분 어긋남 최대'의 상위 0.1%(p999) × 1.5 (하루 한 번 다시 잰다). 3분 넘게 이어지면 '기준 넘음'.
  2곳 이상(일본 기상청 쓰나미 정보가 나와 있으면 1곳)이면 쓰나미 의심 — 알림은 quake_alerts.py 가 낸다.
  2026-11-02 (사용자): 쓰나미 근거(규모·거리 기준의 지진 · 공식 쓰나미 정보)가 있을 때만 '쓰나미 의심 후보'(over), 없으면 '조위 이상'(anom) — 규칙은 tsunami_gate.py.
  2026-10-27 잰 p999: 일본 3.6(이시가키지마)~37.7(하코다테) · 부산 29 · 러시아 3.9(페트로파블롭스크)~24.1 · 사이판 39 cm. 노토·미나미토리시마는 그날 자료가 비어 있었다.
빈 분: 6분 안쪽 빈칸은 앞뒤를 선으로 이어 채운다. 마지막 106분 안에 더 긴 빈칸이 있으면 그 회는 어긋남을 재지 않는다. 마지막 값이 30분 넘게 묵었으면 '늦음'(세지 않는다).
화면·알림이 부를 때만 받는다(5분 보관, 받는 동안은 뒤에서 — 부른 쪽은 기다리지 않는다). 5분마다 39곳 = 하루 약 11,000건 + 기준 다시 재기 하루 39건."""
from coastal.failures import TideError, problem
import json
import os
import threading
import time
from datetime import datetime, timedelta, timezone

import requests

from coastal.description import how as describe
from coastal.paths import SETTINGS_FILE
from coastal.policy import FACTOR, RUN_MIN
from coastal.residuals import residual as observations_residual
from coastal.smoothing import med3
import secret_vault
import tsunami_gate  # 쓰나미 근거(지진·공식 정보)와 풍랑 표시 (2026-11-02)

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(HERE, "atlas_data", "ioc_tide")
API = "https://api.ioc-sealevelmonitoring.org/v2"
HTTP = requests.Session()
HTTP.headers.update({"User-Agent": "Mozilla/5.0 (AISiLa Terminal; personal viewer)", "Accept": "application/json"})
BOX = (115.0, 15.0, 165.0, 55.0)  # 서·남·동·북
MAX_RATE, LIST_FRESH_H, LATE_S, GAP_FILL, EVERY_S = 2, 24, 1800, 6, 300  # 간격(분) 상한 · 목록에 남길 마지막 자료 나이 · '늦음' · 이어 채울 빈칸(분) · 받는 간격(초)
COUNTRY_KO = {"Japan": "일본", "Russia": "러시아", "Korea, Southern [Han Kook]": "한국", "Mariana Islands": "북마리아나", "Philippines": "필리핀",
              "USA": "미국", "Taiwan (Province of China)": "대만", "China": "중국", "Pacific Islands": "태평양 섬"}
NAME_KO = {"abas": "아바시리", "abur": "아부라쓰", "chij": "지치지마", "fuka": "후카우라", "hako": "하코다테", "hana": "하나사키", "hmda": "하마다",
           "ishig": "이시가키지마", "kush": "구시로", "kusm": "구시모토", "mera": "메라", "mins": "미나미토리시마", "naga": "나가사키", "naha": "나하",
           "noto": "노토", "ofun": "오후나토", "omae": "오마에자키", "sado": "사도", "saig": "사이고", "tosa": "도사시미즈", "toya": "도야마", "waka": "왓카나이",
           "busa": "부산", "saip": "사이판", "khol": "홀름스크", "kors": "코르사코프", "kuri": "쿠릴스크", "naho": "나홋카", "petr": "페트로파블롭스크",
           "poro": "포로나이스크", "posi": "포시예트", "preo": "프레오브라제니예", "rudn": "루드나야프리스탄", "seve2": "세베로쿠릴스크", "sosu": "소수노보",
           "sove": "소베츠카야가반", "star": "스타로두브스코예", "ugle": "우글레고르스크", "vlad": "블라디보스토크"}
LOCK = threading.Lock()
STATE = {"at": 0.0, "busy": False, "rows": {}, "error": "", "base_at": 0.0, "base": None, "list": None}
utcday = lambda: datetime.now(timezone.utc).strftime("%Y-%m-%d")


def key():
    return secret_vault.get_secret("ioc_slsmf_key")


def get(path, params):
    k = key()
    if not k: raise TideError("열쇠 없음 (ioc_slsmf_key)")
    res = HTTP.get(API + path, params=params, headers={"X-API-KEY": k}, timeout=90)
    if res.status_code in (401, 403): raise TideError(f"HTTP {res.status_code} · 열쇠를 확인 (gauges_API 승인 · api.php 의 v2 열쇠)")
    if res.status_code != 200: raise TideError(f"HTTP {res.status_code}")
    return res.json()


def stations():
    """쓸 관측소 — 하루 한 번 목록을 받아 고른다. 파일에 남겨 재시작 뒤에도 쓰고, 받지 못하면 전 목록 그대로"""
    path = os.path.join(DIR, "stations.json")
    L = STATE["list"]
    if L is None:
        try:
            with open(path, encoding="utf-8") as f: L = json.load(f); STATE["list"] = L
        except (OSError, ValueError): L = None
    if L and time.time() - L.get("at", 0) < 86400: return L["items"]
    try: raw = get("/stations", {"showall": "all", "limit": 5000})
    except Exception: return (L or {}).get("items", [])
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    items = []
    for x in raw if isinstance(raw, list) else []:
        lon, lat = x.get("Lon"), x.get("Lat")
        if lon is None or lat is None or not (BOX[0] <= lon <= BOX[2] and BOX[1] <= lat <= BOX[3]): continue
        if (x.get("rate") or 99) > MAX_RATE or x.get("sensor") in ("prt", "prte") or x.get("status") != 1: continue
        try: age = (now - datetime.strptime(str(x.get("lasttime") or "")[:19], "%Y-%m-%d %H:%M:%S")).total_seconds() / 3600
        except ValueError: continue
        if age > LIST_FRESH_H: continue
        code = x["Code"]
        items.append({"code": code, "name": NAME_KO.get(code, x.get("Location") or code), "en": x.get("Location") or "", "country": COUNTRY_KO.get(x.get("countryname"), x.get("countryname") or ""),
                      "lon": round(float(lon), 4), "lat": round(float(lat), 4), "sensor": x.get("sensor") or "", "rate": x.get("rate")})
    if not items: return (L or {}).get("items", [])
    L = {"at": time.time(), "items": items}
    os.makedirs(DIR, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f: json.dump(L, f, ensure_ascii=False, indent=1)
    STATE["list"] = L
    return items


def series(st, minutes):
    """→ (1분 칸 목록 cm — 빈칸은 None, 마지막 값의 시각 epoch). 6분 안쪽 빈칸은 앞뒤를 선으로 잇는다"""
    now = datetime.now(timezone.utc)
    q = {"timestart": (now - timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M"), "timestop": now.strftime("%Y-%m-%dT%H:%M"), "limit": 150000}
    if st.get("sensor"): q["includesensors[]"] = st["sensor"]
    rows = get(f"/stations/{st['code']}/data", q)
    m = {}
    for r in rows if isinstance(rows, list) else []:
        v = r.get("slevel")
        if not isinstance(v, (int, float)) or v <= -900: continue
        try: t = int(datetime.strptime(str(r.get("stime"))[:16], "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc).timestamp() // 60)
        except ValueError: continue
        m[t] = v * 100.0
    if not m: return [], None
    t0, t1 = min(m), max(m)
    out, last = [], None
    for t in range(t0, t1 + 1):
        if t in m: out.append(m[t]); last = t; continue
        nxt = next((u for u in range(t + 1, min(t + GAP_FILL, t1) + 1) if u in m), None)
        out.append(m[last] + (m[nxt] - m[last]) * (t - last) / (nxt - last) if last is not None and nxt is not None and nxt - last <= GAP_FILL else None)
    return out, t1 * 60


def residual(g):
    """마지막 15분 어긋남(cm) — 마지막 106칸에 빈칸이 있으면 None"""
    seg = g[-106:]
    if len(seg) < 106 or any(v is None for v in seg): return None
    return observations_residual(med3(seg))


def baseline(items):
    """관측소마다 p999 (지난 이틀) — 하루 한 번(UTC 날짜). 파일에 남겨 재시작 뒤에도 쓴다"""
    path = os.path.join(DIR, "baseline.json")
    b = STATE["base"]
    if b is None:
        try:
            with open(path, encoding="utf-8") as f: b = json.load(f); STATE["base"] = b
        except (OSError, ValueError): b = None
    today = bool(b) and b.get("day") == utcday()
    todo = [st for st in items if not today or st["code"] not in b.get("tried", [])]  # 오늘 이미 잰 곳은 건너뛴다 (새로 생긴 관측소만)
    if not todo: return b
    out = {"day": utcday(), "p999": dict((b or {}).get("p999", {})), "tried": list(b.get("tried", [])) if today else [], "how": "지난 이틀 1분 해수면 · 3점 중앙값 · [t-105,t-15] 2차식 → 15분 어긋남 최대의 상위 0.1%"}
    for st in todo:
        out["tried"].append(st["code"])
        try: g, _ = series(st, 2 * 1440)
        except Exception: continue
        finally: time.sleep(0.5)
        m = []
        for t in range(105, len(g), 2):
            r = residual(g[:t + 1])
            if r: m.append(max(abs(v) for v in r))
        if len(m) > 200: m.sort(); out["p999"][st["code"]] = round(m[int(0.999 * (len(m) - 1))], 1)
    os.makedirs(DIR, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f: json.dump(out, f, ensure_ascii=False, indent=1)
    STATE["base"] = out
    return out


def refresh():
    try:
        items = stations()
        base = baseline(items).get("p999", {}) if STATE["base_at"] < time.time() - 3600 or not STATE["base"] else STATE["base"].get("p999", {})
        STATE["base_at"] = time.time()
        rows, err = {}, ""
        for st in items:
            r = {k: st[k] for k in ("code", "name", "en", "country", "lon", "lat")}
            r.update(tide=None, res=None, peak=None, lim=None, run=0, state="nodata", ts=None, error="", basis="", wx="")
            try:
                g, ts = series(st, 135)
                if ts:
                    r["ts"] = ts; r["tide"] = next((round(v, 1) for v in reversed(g) if v is not None), None)
                    res = residual(g)
                    if time.time() - ts > LATE_S: r["state"] = "late"
                    elif res:
                        r["res"] = round(res[-1], 1); r["peak"] = round(max(res, key=abs), 1)
                        p = base.get(st["code"])
                        if p:
                            lim = round(p * FACTOR, 1); r["lim"] = lim
                            run = 0
                            for v in reversed(res):
                                if abs(v) > lim: run += 1
                                else: break
                            r["run"] = run
                            r["state"] = "over" if run >= RUN_MIN else "high" if abs(res[-1]) > p else "normal"
                            if r["state"] == "over":  # 2026-11-02: 근거(지진·공식 쓰나미 정보)가 없으면 '조위 이상'으로만
                                r["basis"] = tsunami_gate.basis(r["lat"], r["lon"])
                                if not r["basis"]: r["state"] = "anom"
                        else: r["state"] = "nobase"
                    else: r["state"] = "gap"
            except Exception as e:
                r["error"] = problem(e); err = r["error"]
            try: r["wx"] = tsunami_gate.weather(r["lat"], r["lon"])  # 풍랑·강풍 특보 (표시만)
            except Exception: pass
            rows[st["code"]] = r
            time.sleep(0.3)
        with LOCK: STATE.update(at=time.time(), rows=rows, error=err if rows and all(x["error"] for x in rows.values()) else ("" if rows else "관측소 목록을 받지 못함"))
    except Exception as e:
        with LOCK: STATE.update(at=time.time(), error=problem(e))
    finally:
        STATE["busy"] = False


def state():
    """지금 상태 (5분 보관). 오래됐으면 뒤에서 새로 받기 시작하고, 받아 둔 것을 바로 돌려준다"""
    with LOCK:
        if not key(): return {"at": 0, "rows": [], "error": "", "busy": False, "need": True}
        if time.time() - STATE["at"] > EVERY_S and not STATE["busy"]:
            STATE["busy"] = True
            threading.Thread(target=refresh, daemon=True, name="ioc_tide").start()
        return {"at": int(STATE["at"]), "rows": list(STATE["rows"].values()), "error": STATE["error"], "busy": STATE["busy"]}


def suspect(official=False):
    """쓰나미 의심인 관측소 목록 (기준을 3분 넘게 넘는 곳). 2곳 이상, 공식 쓰나미 정보가 있으면 1곳 이상일 때만 돌려준다"""
    over = [r for r in state()["rows"] if r["state"] == "over" or (official and r["state"] == "anom")]  # 공식 정보가 나온 뒤 아직 다시 재기 전이면 anom 도 센다
    return over if len(over) >= (1 if official else 2) else []


STATE_KO = {"normal": "평소", "high": "평소보다 큼", "over": "기준 넘음 — 쓰나미 의심 후보 (근거 있음)", "anom": "조위 이상 — 쓰나미 근거 없음 (풍랑·부진동 가능, 알림 안 냄)", "nobase": "기준 재는 중", "nodata": "자료 없음",
            "late": "자료 늦음 (30분 넘게 새 값 없음 — 세지 않음)", "gap": "최근 자료에 빈칸 (이번엔 재지 않음)"}


def layer(q):
    """레이어 '동아시아 해안 조위 (IOC)' — 관측소마다 15분 어긋남(cm) 표지"""
    st = state()
    if st.get("need"): return {"cols": [], "rows": [], "need": "ioc_slsmf_key"}
    cols = ["lon", "lat", "b", "state", "name", "country", "en", "code", "tide", "res", "peak", "lim", "run", "ts", "how"]
    rows = []
    for r in st["rows"]:
        b = "–" if r["res"] is None else f"{r['res']:+.0f}"
        how = describe(r, STATE_KO)
        rows.append([r["lon"], r["lat"], b, r["state"], r["name"], r["country"], r["en"], r["code"], r["tide"], r["res"], r["peak"], r["lim"], r["run"], r["ts"], how])
    out = {"cols": cols, "rows": rows, "every": 60}
    if st["error"]: out["error"] = st["error"]
    elif not rows: out["note"] = "처음 받는 중 (기준을 처음 재면 2~3분)"
    return out


LAYERS = {"ioc_tide": layer}
