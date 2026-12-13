"""한국 해안 조위계 — 쓰나미 의심 감지 (2026-10-27 사용자: 조위계 연결 · 기준은 「관측소별 기준 (권장)」).

자료: 해양수산부 국립해양조사원_조위관측소 최신 관측데이터 (공공데이터포털 15155508) — 1분 간격 조위(cm), 약 6분 늦게 올라온다.
  https://apis.data.go.kr/1192136/dtRecent/GetDTRecentApiService?obsCode=DT_xxxx&reqDate=YYYYMMDD&min=1&numOfRows≤300 (최신 것부터)
  열쇠: settings.json 의 data_go_kr_key (공공데이터포털 인증키는 계정마다 하나 — 이 API 활용신청만 하면 같은 키). 개발계정 하루 10,000건.
  ※ 따로 두었던 khoa_key 칸은 2026-10-27 사용자 말로 지웠다("khoa키는 공공데이터포털꺼라서 그줄을 지워도 지장없는거면 지우라해").
관측소: 동해안·남해안·제주 18곳 (서해는 조차가 커서 뺐다). 5분마다 18곳 = 하루 약 5,200건 + 기준 다시 재기 하루 1번 약 180건.

어긋남: 각 관측소의 1분 조위를 3점 중앙값으로 튐을 고르고, [t-105, t-15]분을 2차식(조석)으로 맞춰 [t-14, t]를 내다본 값과 실제의 차이(cm).
기준(관측소마다): 지난 이틀 1분 자료에서 같은 방법의 '15분 어긋남 최대'의 상위 0.1%(p999) × 1.5 — 하루 한 번 다시 잰다.
  2026-10-27 잰 값(p999): 속초 31 · 묵호 40 · 동해항 29 · 후포 32 · 울릉도 58 · 포항 77 · 울산 29 · 부산항신항 28 · 거제도 19 · 통영 31 · 마산 74 · 여수 19 · 제주 7 · 서귀포 13 · 성산포 8 cm
  (2024 노토 지진해일: 묵호 82 · 후포 54 cm — 기상청 분석보고서)
쓰나미 의심: 기준을 넘는 것이 3분 넘게 이어지는 관측소가 2곳 이상 (가덕도·거문도는 자료 튐이 커서 표시만 — 세지 않는다).
  일본·한국 공식 쓰나미 정보가 나와 있으면(일본 기상청 쓰나미 예보 이상) 1곳만 넘어도. 알림은 quake_alerts.py 가 낸다.
  2026-11-02 (사용자 "파도가 단순하게 거칠뿐인것도 쓰나미로 잡는거같어"): 쓰나미 근거(규모·거리 기준의 지진 — 미국 태평양 쓰나미경보센터 첫 판단 단계 ·
  공식 쓰나미 정보)가 있을 때만 '쓰나미 의심 후보'(over). 근거가 없으면 '조위 이상'(anom) — 풍랑·부진동으로도 이만큼 커진다. 알림도 over 만 센다.
  관측소 80km 안 풍랑·강풍 특보는 표시만(기준은 그대로). 규칙과 값은 tsunami_gate.py.
화면·알림이 부를 때만 받는다(5분 보관, 받는 동안은 뒤에서 — 부른 쪽은 기다리지 않는다)."""
import json
import os
import threading
import time
import urllib.parse
from datetime import datetime, timedelta, timezone

import requests

import secret_vault
import tsunami_gate  # 쓰나미 근거(지진·공식 정보)와 풍랑 표시 (2026-11-02)

HERE = os.path.dirname(os.path.abspath(__file__))
KST = timezone(timedelta(hours=9))  # 관측 시각·날짜는 한국 시각 (컨테이너 시계가 UTC여도)
kday = lambda back=0: (datetime.now(KST) - timedelta(days=back)).strftime("%Y%m%d")
SETTINGS_FILE = os.path.join(os.getenv("TERMINAL_DATA_DIR") or os.path.join(HERE, "data"), "settings.json")
BASE_FILE = os.path.join(HERE, "atlas_data", "kr_tide", "baseline.json")
URL = "https://apis.data.go.kr/1192136/dtRecent/GetDTRecentApiService"
HTTP = requests.Session()
HTTP.headers.update({"User-Agent": "Mozilla/5.0 (AISiLa Terminal; personal viewer)"})
STATIONS = {  # 코드: (이름, 경도, 위도) — 2026-10-27 DT_0001~0110 을 불러 확인
    "DT_0012": ("속초", 128.594, 38.207), "DT_0006": ("묵호", 129.116, 37.550), "DT_0057": ("동해항", 129.144, 37.495), "DT_0011": ("후포", 129.453, 36.678),
    "DT_0039": ("왕돌초", 129.732, 36.719), "DT_0013": ("울릉도", 130.914, 37.491), "DT_0091": ("포항", 129.376, 36.052), "DT_0020": ("울산", 129.387, 35.502),
    "DT_0056": ("부산항신항", 128.785, 35.078), "DT_0063": ("가덕도", 128.811, 35.024), "DT_0029": ("거제도", 128.699, 34.801), "DT_0014": ("통영", 128.435, 34.828),
    "DT_0062": ("마산", 128.576, 35.197), "DT_0016": ("여수", 127.766, 34.747), "DT_0031": ("거문도", 127.309, 34.028), "DT_0004": ("제주", 126.543, 33.528),
    "DT_0010": ("서귀포", 126.562, 33.240), "DT_0022": ("성산포", 126.928, 33.475)}
SHOW_ONLY = {"DT_0063", "DT_0031"}  # 가덕도·거문도: 평소에도 2m 가까운 튐 — 지도에만
FACTOR, RUN_MIN, EVERY_S = 1.5, 3, 300  # 기준 = p999 × FACTOR · 이만큼(분) 넘게 이어져야 · 받는 간격(초)
LOCK = threading.Lock()
STATE = {"at": 0.0, "busy": False, "rows": {}, "error": "", "base_at": 0.0, "base": None}


def key():
    return secret_vault.get_secret("data_go_kr_key")


def fetch(code, day, rows=120, page=1):
    """→ [(시각 'YYYY-MM-DD HH:MM', 조위 cm)] 오래된 것부터"""
    k = key()
    if not k: raise RuntimeError("열쇠 없음 (data_go_kr_key)")
    q = {"serviceKey": k, "type": "json", "pageNo": str(page), "numOfRows": str(rows), "obsCode": code, "reqDate": day, "min": "1"}
    res = HTTP.get(URL + "?" + urllib.parse.urlencode(q), timeout=30)
    if res.status_code != 200:
        raise RuntimeError(f"HTTP {res.status_code}" + (" · 열쇠가 이 API에 등록되지 않음(활용신청 확인)" if "NOT_REGISTERED" in res.text else ""))
    d = res.json(); head = d.get("header") or {}
    if head.get("resultCode") not in ("00", None): raise RuntimeError(f"{head.get('resultCode')} {head.get('resultMsg')}")
    it = (((d.get("body") or {}).get("items") or {}).get("item")) or []
    return sorted((x["obsrvnDt"], float(x["bscTdlvHgt"])) for x in it if x.get("bscTdlvHgt") is not None)


def med3(y): return [y[0]] + [sorted(y[i - 1:i + 2])[1] for i in range(1, len(y) - 1)] + [y[-1]] if len(y) >= 3 else list(y)


def quad_pred(xs, ys, xq):
    sx = [sum(x ** k for x in xs) for k in range(5)]; sy = [sum((x ** k) * y for x, y in zip(xs, ys)) for k in range(3)]
    M = [[sx[i + j] for j in range(3)] + [sy[i]] for i in range(3)]
    for c in range(3):
        p = max(range(c, 3), key=lambda r: abs(M[r][c])); M[c], M[p] = M[p], M[c]
        for r in range(3):
            if r != c: f = M[r][c] / M[c][c]; M[r] = [a - f * b for a, b in zip(M[r], M[c])]
    a = [M[i][3] / M[i][i] for i in range(3)]
    return [a[0] + a[1] * x + a[2] * x * x for x in xq]


def residual(y):
    """마지막 15분의 어긋남(cm) 15개 — [t-105, t-15]분 2차식으로 내다본 값과의 차이. 자료가 모자라면 None"""
    if len(y) < 106: return None
    t = len(y) - 1; xs = list(range(t - 105, t - 14))
    pred = quad_pred([x - t for x in xs], [y[x] for x in xs], [x - t for x in range(t - 14, t + 1)])
    return [y[x] - p for x, p in zip(range(t - 14, t + 1), pred)]


def series(code):
    """최근 120분 이상 (자정 바로 뒤면 어제 끝을 이어 붙인다)"""
    rows = fetch(code, kday(), 120)
    if len(rows) < 110:
        rows = fetch(code, kday(1), 120) + rows
    return rows


def baseline():
    """관측소마다 p999 (지난 이틀) — 하루 한 번. 파일에 남겨 재시작 뒤에도 쓴다"""
    b = STATE["base"]
    if b is None:
        try:
            with open(BASE_FILE, encoding="utf-8") as f: b = json.load(f); STATE["base"] = b
        except (OSError, ValueError): b = None
    if b and b.get("day") == kday(): return b
    out = {"day": kday(), "p999": {}, "how": "지난 이틀 1분 조위 · 3점 중앙값 · [t-105,t-15] 2차식 → 15분 어긋남 최대의 상위 0.1%"}
    for code in STATIONS:
        rows = []
        for back in (2, 1):
            d0 = kday(back)
            for page in range(1, 6):
                try: part = fetch(code, d0, 300, page)
                except Exception: part = []
                rows += part; time.sleep(0.3)
                if len(part) < 300: break
        y = med3([v for _, v in sorted(dict(rows).items())])
        m = []
        for t in range(105, len(y), 2):
            r = residual(y[:t + 1])
            if r: m.append(max(abs(v) for v in r))
        if len(m) > 200: m.sort(); out["p999"][code] = round(m[int(0.999 * (len(m) - 1))], 1)
    if out["p999"]:
        os.makedirs(os.path.dirname(BASE_FILE), exist_ok=True)
        with open(BASE_FILE, "w", encoding="utf-8") as f: json.dump(out, f, ensure_ascii=False, indent=1)
        STATE["base"] = out
    return out


def refresh():
    try:
        base = baseline().get("p999", {}) if STATE["base_at"] < time.time() - 3600 or not STATE["base"] else STATE["base"].get("p999", {})
        STATE["base_at"] = time.time()
        rows, err = {}, ""
        for code, (name, lon, lat) in STATIONS.items():
            r = {"code": code, "name": name, "lon": lon, "lat": lat, "tide": None, "res": None, "lim": None, "run": 0, "state": "nodata", "ts": None, "error": "", "basis": "", "wx": ""}
            try:
                s = series(code)
                if s:
                    y = med3([v for _, v in s]); r["tide"] = s[-1][1]
                    r["ts"] = int(datetime.strptime(s[-1][0], "%Y-%m-%d %H:%M").replace(tzinfo=KST).timestamp())
                    res = residual(y)
                    if res:
                        r["res"] = round(res[-1], 1); r["peak"] = round(max(res, key=abs), 1)
                        p = base.get(code)
                        if p:
                            lim = round(p * FACTOR, 1); r["lim"] = lim
                            run = 0
                            for v in reversed(res):
                                if abs(v) > lim: run += 1
                                else: break
                            r["run"] = run
                            r["state"] = "show" if code in SHOW_ONLY else "over" if run >= RUN_MIN else "high" if abs(res[-1]) > p else "normal"
                            if r["state"] == "over":  # 2026-11-02: 근거(지진·공식 쓰나미 정보)가 없으면 '조위 이상'으로만 — 풍랑·부진동으로도 이만큼 커진다
                                r["basis"] = tsunami_gate.basis(lat, lon)
                                if not r["basis"]: r["state"] = "anom"
                        else: r["state"] = "show" if code in SHOW_ONLY else "nobase"
            except Exception as e:
                r["error"] = str(e)[:120]; err = r["error"]
            try: r["wx"] = tsunami_gate.weather(lat, lon)  # 풍랑·강풍 특보 (표시만)
            except Exception: pass
            rows[code] = r
            time.sleep(0.3)
        with LOCK: STATE.update(at=time.time(), rows=rows, error=err if all(x["error"] for x in rows.values()) else "")
    finally:
        STATE["busy"] = False


def state():
    """지금 상태 (5분 보관). 오래됐으면 뒤에서 새로 받기 시작하고, 받아 둔 것을 바로 돌려준다"""
    with LOCK:
        stale = time.time() - STATE["at"] > EVERY_S
        if stale and not STATE["busy"]:
            STATE["busy"] = True
            threading.Thread(target=refresh, daemon=True, name="kr_tide").start()
        return {"at": int(STATE["at"]), "rows": list(STATE["rows"].values()), "error": STATE["error"], "busy": STATE["busy"]}


def suspect(official=False):
    """쓰나미 의심인 관측소 목록 (세는 관측소에서 기준을 3분 넘게 넘는 곳). 2곳 이상, 공식 쓰나미 정보가 있으면 1곳 이상일 때만 돌려준다"""
    over = [r for r in state()["rows"] if r["state"] == "over" or (official and r["state"] == "anom")]  # 공식 정보가 나온 뒤 아직 다시 재기 전이면 anom 도 센다
    return over if len(over) >= (1 if official else 2) else []


STATE_KO = {"normal": "평소", "high": "평소보다 큼", "over": "기준 넘음 — 쓰나미 의심 후보 (근거 있음)", "anom": "조위 이상 — 쓰나미 근거 없음 (풍랑·부진동 가능, 알림 안 냄)", "show": "표시만 (자료 튐이 커서 세지 않음)", "nobase": "기준 재는 중", "nodata": "자료 없음"}


def how(r, labels=None):
    """상태 글 — 근거(쓰나미 근거 지진·공식 정보)·특보·오류를 붙인다. ioc_tide 도 쓴다"""
    s = (labels or STATE_KO).get(r["state"], r["state"])
    if r.get("basis"): s += " · 근거: " + r["basis"]
    if r.get("wx"): s += " · 특보: " + r["wx"]
    if r.get("error"): s += " · " + r["error"]
    return s


def layer(q):
    """레이어 '한국 해안 조위 (국립해양조사원)' — 관측소마다 15분 어긋남(cm) 표지"""
    st = state()
    cols = ["lon", "lat", "b", "state", "name", "code", "tide", "res", "peak", "lim", "run", "ts", "how"]
    rows = []
    for r in st["rows"]:
        b = "–" if r["res"] is None else f"{r['res']:+.0f}"
        rows.append([r["lon"], r["lat"], b, r["state"], r["name"], r["code"], r["tide"], r["res"], r.get("peak"), r["lim"], r["run"], r["ts"],
                     how(r)])
    out = {"cols": cols, "rows": rows, "every": 60}
    if st["error"]: out["error"] = st["error"]
    elif not rows: out["note"] = "처음 받는 중 (1~2분)"
    return out


LAYERS = {"kr_tide": layer}
