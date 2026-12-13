"""국가교통정보센터(openapi.its.go.kr) 호출의 달 단위 셈과 멈춤 — 2026-10-16, API별로 고침 2026-10-17.

열쇠(its_kr_key) 하나를 여럿이 같이 쓴다: 관제 지도의 레이어(atlas.py · its_feeds.py, 'map'), 길 찾기의 실시간 교통·가변 속도제한·교통예측(nav_kr.py, 'nav'),
CCTV 연구의 영상 모으기(내 PC의 스크립트가 NAS를 거쳐 부른다, 'cctv'). 2026-10-15 밤 그쪽의 '월간 API 호출 한도'를 넘겨 셋이 함께 멈췄다.
2026-10-16 사용자가 월 10만 건으로 늘렸다. 그쪽 인증키 화면(2026-10-17 사용자가 보여 줌)에 따르면 **한도는 API마다 따로 10만 건**이다
(교통소통정보 · 돌발상황정보 · CCTV 화상자료 · 교통예측정보 · VDS · VMS · 주의운전구간 · VSL · 위험물질 운송차량 사고정보 · 재난상황정보). 그래서:
  - 이달(한국 시각) 호출 수를 API별로, 그리고 쓰는 곳별로 센다 → data/its_usage.json (5초마다·꺼질 때). 달이 바뀌면 0부터.
  - 한도는 settings.json 의 its_month_limit (없으면 100,000 — API마다 같은 값). 그 API의 이달 호출이 90%에 닿으면 영상 모으기('cctv')부터 멈추고,
    99%에서 지도·길 찾기도 멈춘다 — 지도와 길 찾기가 월말 전에 끊기지 않게.
  - 이 셈은 이 서버가 켜진 뒤부터만 안다. 그 전에 쓴 몫은 settings.json 의 its_month_seed 로 맞춘다:
    {"month": "2026-10", "at": "2026-10-17 23:00", "cctvInfo": 1091, ...} — 그쪽 화면의 숫자를 그 시각에 적은 것. 그 시각(시 단위) 뒤로 센 것을 더한다.
  - 그쪽이 '월간 한도 초과'(resultCode 4001)라고 답하면 그 API를 한 시간 동안 부르지 않고, 그 뒤 한 번 다시 묻는다
    (우리 셈과 그쪽 셈이 달라도 헛호출을 줄이고, 증설이 승인되면 한 시간 안에 저절로 풀린다).
열쇠 값은 다루지 않는다 — 세고 막기만 한다."""
import atexit
import json
import os
import threading
import time

BASE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.getenv("TERMINAL_DATA_DIR") or os.path.join(BASE, "data")
SETTINGS_FILE, USAGE_FILE = os.path.join(DATA_DIR, "settings.json"), os.path.join(DATA_DIR, "its_usage.json")
DEFAULT_LIMIT = 60_000
STOP_AT = {"cctv": 0.90, "map": 0.99, "nav": 0.99}  # 쓰는 곳별로 그 API 이달 한도의 몇 %에서 멈추나
WHAT = {"cctv": "CCTV 영상 모으기(연구)", "map": "관제 지도의 레이어", "nav": "길 찾기"}
API_KO = {"trafficInfo": "교통소통정보", "eventInfo": "돌발상황정보", "cctvInfo": "CCTV 화상자료", "bypassFCastInfo": "교통예측정보", "vdsInfo": "차량검지기(VDS)",
          "vmsInfo": "도로전광표지(VMS)", "vslInfo": "가변형 속도제한표지(VSL)", "dangerousCarInfo": "위험물질 운송차량 사고정보", "disasterInfo": "재난상황정보"}
REST = 3600  # 그쪽이 '한도 초과'라고 답한 뒤 쉬는 초
LOCK = threading.Lock()
USE = {"month": "", "calls": 0, "by": {}, "days": {}, "api": {}, "api_h": {}, "refused_until": 0.0, "refused_at": "", "refused_api": {}, "stopped": {}}
SAVED, LIMIT, SEED = {"at": 0.0}, {"at": 0.0, "value": DEFAULT_LIMIT}, {"at": 0.0, "value": {}}


class QuotaStop(RuntimeError):
    """한도 때문에 부르지 않았다 (보여도 되는 글 — 열쇠·주소가 없다)"""


def kst(fmt, t=None): return time.strftime(fmt, time.gmtime((time.time() if t is None else t) + 9 * 3600))


def _settings():
    with open(SETTINGS_FILE, "r", encoding="utf-8") as f: return json.load(f)


def limit():
    """API 하나의 이달 한도 (settings.json 의 its_month_limit — 1분마다 다시 읽는다)"""
    if time.time() - LIMIT["at"] > 60:
        LIMIT["at"] = time.time()
        try:
            v = _settings().get("its_month_limit")
            LIMIT["value"] = min(DEFAULT_LIMIT, max(1000, int(v))) if v not in (None, "") else DEFAULT_LIMIT
        except Exception: LIMIT["value"] = DEFAULT_LIMIT
    return LIMIT["value"]


def seed():
    """그쪽 화면에서 옮겨 적은 이달 쓴 양 (settings.json 의 its_month_seed — 1분마다 다시 읽는다). 이달 것이 아니면 빈 것"""
    if time.time() - SEED["at"] > 60:
        SEED["at"] = time.time()
        try:
            v = _settings().get("its_month_seed") or {}
            SEED["value"] = v if isinstance(v, dict) and v.get("month") == kst("%Y-%m") else {}
        except Exception: SEED["value"] = {}
    return SEED["value"]


def _hour_key(t=None): return kst("%m%d%H", t)


def _seed_hour(s):
    """its_month_seed 의 at('YYYY-MM-DD HH:MM') → 시 단위 열쇠 'MMDDHH'. 없으면 ''(이달 처음부터 더한다)"""
    at = str(s.get("at") or "")
    return at[5:7] + at[8:10] + at[11:13] if len(at) >= 13 else ""


def used(api):
    """그 API의 이달 쓴 양 = 옮겨 적은 값 + 그 시각(시 단위, 그 시를 넣는다) 뒤로 센 것 (LOCK 안에서 부른다)"""
    s = seed()
    if api in s:
        try: base = int(s[api])
        except (TypeError, ValueError): base = 0
        h0 = _seed_hour(s)
        return base + sum(c.get(api, 0) for h, c in USE["api_h"].items() if h >= h0)
    return USE["api"].get(api, 0)


def _roll():
    """달(한국 시각)이 바뀌었으면 0부터. 처음 불릴 때는 파일에 남은 이달 치를 이어받는다 (LOCK 안에서 부른다)"""
    month = kst("%Y-%m")
    if USE["month"] == month: return
    kept = {}
    if not USE["month"]:
        try:
            with open(USAGE_FILE, "r", encoding="utf-8") as f: kept = json.load(f)
        except Exception: kept = {}
    USE.update(month=month, calls=0, by={}, days={}, api={}, api_h={}, refused_until=0.0, refused_at="", refused_api={}, stopped={})
    if kept.get("month") == month:
        USE["calls"] = int(kept.get("calls") or 0)
        for name in ("by", "days", "api"): USE[name] = {str(k): int(v) for k, v in (kept.get(name) or {}).items()}
        USE["api_h"] = {str(h): {str(k): int(v) for k, v in (c or {}).items()} for h, c in (kept.get("api_h") or {}).items()}
        USE["refused_api"] = {str(k): float(v) for k, v in (kept.get("refused_api") or {}).items()}
        USE["refused_until"], USE["refused_at"] = float(kept.get("refused_until") or 0), str(kept.get("refused_at") or "")


def _save(force=False):
    if not force and time.time() - SAVED["at"] < 5: return
    SAVED["at"] = time.time()
    with LOCK: snap = json.dumps({k: USE[k] for k in ("month", "calls", "by", "days", "api", "api_h", "refused_until", "refused_at", "refused_api")}, ensure_ascii=False)
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        tmp = USAGE_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f: f.write(snap)
        os.replace(tmp, USAGE_FILE)
    except Exception: pass  # 못 적어도 세는 일은 메모리에서 계속한다


atexit.register(lambda: USE["month"] and _save(True))  # 서버를 끌 때 마지막 몇 건까지 적어 둔다 (한 번도 세지 않았으면 쓰지 않는다 — 이 모듈만 불러 쓰는 PC 스크립트가 빈 파일을 만들지 않게)


def take(use, api=""):
    """부르기 바로 전에: 그 API의 이달 몫이 남았으면 한 건을 세고, 아니면 QuotaStop. use = 'map' | 'nav' | 'cctv', api = 주소의 이름(cctvInfo 등)"""
    name = API_KO.get(api, api or "국가교통정보센터")
    with LOCK:
        _roll()
        now, cap = time.time(), limit()
        until = max(USE["refused_until"], USE["refused_api"].get(api, 0.0))
        if until > now:
            raise QuotaStop(f"국가교통정보센터가 이달 {name} 호출 한도를 넘었다고 답해 쉬는 중입니다 ({max(1, round((until - now) / 60))}분 뒤 한 번 다시 물어봅니다. 증설이 승인됐거나 다음 달이면 그때 풀립니다)")
        share, have = STOP_AT.get(use, 0.99), used(api) if api else USE["calls"]
        if have >= share * cap:
            USE["stopped"][f"{use}:{api}"] = kst("%Y-%m-%d %H:%M")
            raise QuotaStop(f"국가교통정보센터 이달 {name} 호출이 {have:,}건으로 한도 {cap:,}건의 {round(share * 100)}%에 닿아 {WHAT.get(use, use)}을(를) 멈췄습니다 (다음 달 1일에 풀립니다)")
        USE["calls"] += 1
        USE["by"][use] = USE["by"].get(use, 0) + 1
        day = kst("%Y-%m-%d")
        USE["days"][day] = USE["days"].get(day, 0) + 1
        if api:
            USE["api"][api] = USE["api"].get(api, 0) + 1
            hk = _hour_key(); bucket = USE["api_h"].setdefault(hk, {})
            bucket[api] = bucket.get(api, 0) + 1
    _save()


def is_refusal(res):
    """그쪽 답이 '월간 호출 한도 초과'인가 (resultCode 4001 — 2026-10-16에 HTTP 401로 왔다)"""
    try:
        head = (res.json() or {}).get("header") or {}
        if str(head.get("resultCode")) == "4001": return True
    except Exception: pass
    try: return "4001" in res.text[:3000] and "한도" in res.text[:3000]
    except Exception: return False


def refused(api=""):
    """그쪽이 '월간 한도 초과'라고 답했을 때: 그 API를 한 시간 동안 부르지 않는다 (그 뒤 한 번 다시 묻는다). api가 없으면 모두"""
    with LOCK:
        _roll()
        if api: USE["refused_api"][api] = time.time() + REST
        else: USE["refused_until"] = time.time() + REST
        USE["refused_at"] = kst("%Y-%m-%d %H:%M") + (f" ({API_KO.get(api, api)})" if api else "")
    _save(True)


REFUSED_TEXT = "국가교통정보센터가 이달 호출 한도를 넘었다고 답했습니다 (한 시간 뒤 한 번 다시 물어봅니다. 증설이 승인됐거나 다음 달이면 그때 풀립니다)"


def status():
    with LOCK:
        _roll()
        cap, now, s = limit(), time.time(), seed()
        names = sorted(set(USE["api"]) | {k for k in s if k in API_KO}, key=lambda k: list(API_KO).index(k) if k in API_KO else 99)
        apis = {k: {"name": API_KO.get(k, k), "used": used(k), "counted": USE["api"].get(k, 0), "share": round(used(k) / cap, 4),
                    "resting_min": max(0, round((USE["refused_api"].get(k, 0) - now) / 60))} for k in names}
        return {"month": USE["month"], "calls": USE["calls"], "limit": cap, "share": round(max([a["share"] for a in apis.values()] or [0]), 4), "by": dict(USE["by"]), "today": USE["days"].get(kst("%Y-%m-%d"), 0),
                "api": apis, "seed_at": str(s.get("at") or ""), "stop_at": {k: int(v * cap) for k, v in STOP_AT.items()}, "refused_at": USE["refused_at"],
                "resting_min": max(0, round((USE["refused_until"] - now) / 60)), "stopped": dict(USE["stopped"])}
