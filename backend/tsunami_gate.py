"""쓰나미 근거 — 조위계(kr_tide · ioc_tide)의 「쓰나미 의심」은 이 근거가 있을 때만 띄운다 (2026-11-02).
사용자: "쓰나미 로직에 대해 수정이 필요할거같은데 파도가 단순하게 거칠뿐인것도 쓰나미로 잡는거같어" → "진행해",
  고른 값(질문 창): 지진 기준 「경보센터 단계」 · 풍랑 표시 「80km」.

근거 ① 공식 쓰나미 정보 — 한국 기상청 지진해일 경보·주의보·정보(kma.tsunami_state — 발표 뒤 24시간, 해제 발표가 나오면 끝)가 먼저,
     없으면 일본 기상청 쓰나미 예보 이상(jp_tsunami.tsunami_state 의 level ≥ 1). 있으면 모든 관측소에 근거가 있다.
근거 ② 지진 — 미국 태평양 쓰나미경보센터(PTWC) 첫 판단 단계. 깊이 100km 미만 지진이 일어난 뒤 24시간 동안:
     규모 6.5~7.0 → 관측소 100km 안 · 7.1~7.5 → 300km 안 · 7.6~7.8 → 1,000km 안 · 7.9 이상 → 거리 상관없이.
     진앙이 바다인지는 따지지 않는다(2024 노토 지진은 진앙이 반도 끝 땅 위였어도 쓰나미를 냈다). 깊이를 모르면(기상청 목록) 얕다고 본다.
     자료: USGS 지난 하루 지진(monitoring.usgs.live_quakes — 5분 보관) + 기상청 지진 목록 7일(monitoring.kr_quakes.kma_quakes — 국외 포함, 규모는 기상청 값).
날씨: 관측소 80km 안에 풍랑·강풍 특보 구역(monitoring.warnings.live_kma_warn — 특보 구역 이름의 대략 자리)이 있으면 이름을 붙인다.
     표시만 하고 기준은 올리지 않는다 — 폭풍 중에 진짜 쓰나미가 와도 놓치지 않게.
근거가 없으면 조위계는 '기준 넘음'을 「조위 이상 — 쓰나미 근거 없음(풍랑·부진동 가능)」(state anom)으로 두고 알림을 내지 않는다.
다른 모듈은 _sources()·_official() 안에서만 불러온다 — 이 파일을 불러올 때는 표준 모듈만 쓰므로 불러오는 차례가 꼬이지 않는다."""
import math
import threading
import time

TIERS = ((7.9, None), (7.6, 1000.0), (7.1, 300.0), (6.5, 100.0))  # (이 규모 이상이면, 관측소까지 이 km 안 — None 은 거리 상관없이)
DEPTH_MAX = 100.0       # km — 이만큼이거나 더 깊은 지진은 근거로 치지 않는다
WINDOW_S = 24 * 3600    # 지진 뒤 이 시간 동안만 근거
WX_KM = 80.0            # 풍랑·강풍 특보 구역까지 (사용자 선택)
WX_KINDS = ("풍랑", "강풍")
EVERY_S = 60            # 근거 자료를 다시 모으는 간격(초) — 받는 쪽(관제 자료 공급 모듈)이 따로 5분·1분 보관한다
RULE = ("쓰나미 근거: 공식 쓰나미 정보(한국 기상청 지진해일 경보·주의보·정보가 먼저 — 발표 뒤 24시간, 해제되면 끝 · 없으면 일본 기상청 예보 이상) 또는 깊이 100km 미만 지진 뒤 24시간 — "
        "규모 6.5~7.0은 관측소 100km 안 · 7.1~7.5는 300km · "
        "7.6~7.8은 1,000km · 7.9 이상은 거리 상관없이(미국 태평양 쓰나미경보센터 첫 판단 단계). 근거가 없으면 조위 이상만 표시하고 알림을 내지 않는다 · "
        "풍랑·강풍 특보가 관측소 80km 안이면 표시만(기준은 그대로)")
LOCK = threading.Lock()
CACHE = {"at": 0.0, "quakes": [], "wx": [], "official": "", "errors": []}


def km(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 6371.0 * 2 * math.asin(min(1.0, math.sqrt(a)))


def reach(mag):
    """규모 → 근거가 닿는 거리 km (None = 거리 상관없이). 근거가 못 되면 -1"""
    for m, d in TIERS:
        if mag >= m: return d
    return -1.0


def num(v):
    try: return float(v)
    except (TypeError, ValueError): return None


def _sources():
    """→ (지진 목록, 특보 목록, 공식 쓰나미 정보 이름 또는 '', 오류들)"""
    quakes, wx, official, errs = [], [], "", []
    try:
        from monitoring.usgs import live_quakes
        t = live_quakes({})
        cols = t.get("cols") or []
        for r in t.get("rows") or []:
            d = dict(zip(cols, r))
            lat, lon, mag = num(d.get("lat")), num(d.get("lon")), num(d.get("mag"))
            if lat is None or lon is None or mag is None: continue
            quakes.append({"src": "USGS", "lat": lat, "lon": lon, "mag": mag, "depth": num(d.get("depth")), "ts": int(num(d.get("ts")) or 0), "name": str(d.get("name") or "")})
    except Exception as e: errs.append("USGS 지진 목록: " + type(e).__name__)
    try:
        from monitoring.kr_quakes import kma_quakes
        rows, err = kma_quakes()  # [lon, lat, 이름, 규모, 진도, 국내/국외, 참고, 시각(초)]
        for r in rows or []:
            lat, lon, mag = num(r[1]), num(r[0]), num(r[3])
            if lat is None or lon is None or mag is None: continue
            quakes.append({"src": "기상청", "lat": lat, "lon": lon, "mag": mag, "depth": None, "ts": int(num(r[7]) or 0), "name": str(r[2] or "")})
        if err: errs.append("기상청 지진 목록: " + err)
    except Exception as e: errs.append("기상청 지진 목록: " + type(e).__name__)
    try:
        from monitoring.warnings import live_kma_warn
        t = live_kma_warn({})
        cols = t.get("cols") or []
        for r in t.get("rows") or []:
            d = dict(zip(cols, r))
            lat, lon = num(d.get("lat")), num(d.get("lon"))
            if d.get("kind") in WX_KINDS and lat is not None and lon is not None: wx.append({"lat": lat, "lon": lon, "name": str(d.get("name") or d.get("kind"))})
    except Exception as e: errs.append("기상특보: " + type(e).__name__)
    official = _official(errs)
    return quakes, wx, official, errs


def _official(errs):
    """공식 쓰나미 정보 이름 또는 '' — 한국 기상청 지진해일 경보·주의보·정보(kma.tsunami_state, 60초 보관)가 먼저, 없으면 일본 기상청 예보 이상. 오류는 errs 에 덧붙인다"""
    try:
        import kma
        k = kma.tsunami_state()
        if k.get("error"): errs.append("기상청 지진해일 정보: " + k["error"])
        if k.get("official"): return "공식 쓰나미 정보(" + k["official"] + ")"
    except Exception as e: errs.append("기상청 지진해일 정보: " + type(e).__name__)
    try:
        import jp_tsunami
        if (jp_tsunami.tsunami_state().get("level") or 0) >= 1: return "공식 쓰나미 정보(일본 기상청)"
    except Exception as e: errs.append("일본 기상청 쓰나미 정보: " + type(e).__name__)
    return ""


def refresh(force=False):
    with LOCK:
        if not force and time.time() - CACHE["at"] < EVERY_S: return dict(CACHE)
    quakes, wx, official, errs = _sources()
    with LOCK:
        CACHE.update(at=time.time(), quakes=quakes, wx=wx, official=official, errors=errs)
        return dict(CACHE)


def official():
    """지금 공식 쓰나미 정보가 있으면 그 이름(한국 기상청이 먼저, 없으면 일본 기상청), 없으면 '' — 조위 알림(quake_alerts)이 '1곳만 넘어도'를 정할 때 쓴다.
    basis() 와 같은 판단(_official)이지만 지진 목록·기상특보는 다시 모으지 않는다: 지진 알림 요청(/quake/alerts) 안에서 불리므로 USGS·기상특보를 받느라 알림이 늦어지지 않게"""
    return _official([])


def basis(lat, lon, now=None):
    """이 자리(관측소)에 쓰나미 근거가 있으면 한 줄 설명, 없으면 ''"""
    c = refresh()
    now = now or time.time()
    if c["official"]: return c["official"]
    best = None
    for q in c["quakes"]:
        if q["ts"] <= 0 or now - q["ts"] > WINDOW_S or q["ts"] - now > 600: continue
        if q["depth"] is not None and q["depth"] >= DEPTH_MAX: continue
        d = reach(q["mag"])
        if d is not None and d < 0: continue
        dist = km(lat, lon, q["lat"], q["lon"])
        if d is not None and dist > d: continue
        if best is None or q["mag"] > best[0]["mag"]: best = (q, dist)
    if not best: return ""
    q, dist = best
    mins = max(0, int((now - q["ts"]) / 60))
    ago = (str(mins) + "분 전") if mins < 60 else (format(mins / 60.0, ".1f") + "시간 전")
    return q["src"] + " 규모 " + format(q["mag"], ".1f") + " " + q["name"] + " · " + format(dist, ",.0f") + "km · " + ago


def weather(lat, lon):
    """관측소 80km 안의 풍랑·강풍 특보 — '동해중부안쪽먼바다 풍랑주의보 (35km)' 꼴, 없으면 ''"""
    c = refresh()
    near = sorted((km(lat, lon, w["lat"], w["lon"]), w["name"]) for w in c["wx"])
    near = [(d, n) for d, n in near if d <= WX_KM]
    if not near: return ""
    out = " · ".join(n + " (" + format(d, ".0f") + "km)" for d, n in near[:2])
    return out + ((" 외 " + str(len(near) - 2) + "곳") if len(near) > 2 else "")


def status():
    c = refresh()
    return {"official": c["official"], "quakes": len(c["quakes"]), "wx": len(c["wx"]), "errors": c["errors"], "rule": RULE}
