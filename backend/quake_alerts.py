"""한국·일본 지진 묶음 — 다른 창에 있어도 뜨는 지진 알림 · 한국 탭의 일본 기상청 진원 비교 · 일본 지진의 한국 영향 (2026-10-27).

사용자 2026-10-27: "그렇게 순서대로 진행하고 일본이든 한국이든 각각의 기준에 따라 일정규모이상의 지진은 사용자가 다른창에 있더라도 알림이 뜨도록해"
  알림 기준 (각 나라 공식 기준을 그대로 — 바꾸려면 아래 값을 고친다):
  · 한국: 기상청 지진 재난문자(지진속보) 기준 — 육지 규모 3.5 이상, 바다 규모 4.0 이상 (2025-12 개편 기준, 세계일보 2025-11-04 보도).
          국외 지진은 기상청이 국내 진도를 적어 낸 것만.
  · 한국 지진해일: 기상청 지진해일 경보·주의보는 발효 중인 동안(발표가 바뀌면 새 알림) · 지진해일정보는 발표 뒤 30분 안. 해제는 알리지 않는다(지도·알림 띠에만).
  · 일본: 기상청 지진 정보에서 관측 최대 진도 5약 이상 + 쓰나미 주의보 이상.
  화면(atlas_alert.js)이 15초마다 /quake/alerts 를 묻고, 새 것이면 브라우저 알림(다른 창·다른 프로그램에 있어도)과 화면 안 알림을 띄운다.
  터미널이 어느 탭에든 열려 있어야 한다(브라우저를 닫으면 알림도 없다).

  GET /quake/alerts    → {"rules": [...], "items": [{id, kind, level, title, body, lat, lon, ts, region}]}  (지난 30분)
  GET /quake/kr_impact → 기상청 국외 지진 정보(7일) — 일본 지진 카드의 '한국 영향'
  레이어 live/kr_quake_jma — 한반도 주변 지진 가운데 일본 기상청도 발표한 것: 일본 기상청 진원(표지) ↔ 한국 기상청 진원(선), 규모·일본 진도 비교
  레이어 live/jp_jma 덮어쓰기 — 일본 지진마다 한국 기상청 국외 지진 정보(국내 영향)를 'kr' 칸에 붙인다"""
import math
import re
import threading
import time

from fastapi import APIRouter

import jp_quake
import jp_tsunami
import kma
import ioc_tide
import kr_tide
import tsunami_gate  # 조위계 쓰나미 근거 — 지진·공식 정보 (2026-11-02)

router = APIRouter(prefix="/quake")
KR_LAND, KR_SEA = 3.5, 4.0  # 기상청 지진속보(재난문자) 기준 규모: 육지 · 바다
JP_SHINDO = ("5-", "5+", "6-", "6+", "7")  # 기상청 지진 정보 기준: 관측 최대 진도 5약 이상
RECENT_S = 30 * 60  # 이만큼 안에 일어난 것만 알림 목록에 둔다
RE_SEA = re.compile(r"해역|바다|해상|앞바다|근해|해협|동해|서해|남해")
RULES = [f"한국(기상청 재난문자 기준): 육지 규모 {KR_LAND} 이상 · 바다 규모 {KR_SEA} 이상 · 국외 지진은 국내 진도가 있을 때",
         "한국 기상청 지진해일 특보·정보: 경보·주의보는 발효 중인 동안 · 정보는 발표 뒤 30분 안 (해제는 알리지 않음)",
         "일본 기상청 발표: 관측 최대 진도 5약 이상 · 쓰나미 주의보 이상",
         f"한국 해안 조위(국립해양조사원 18곳): 관측소마다 평소 흔들림(상위 0.1%)의 {kr_tide.FACTOR}배를 {kr_tide.RUN_MIN}분 넘게 넘는 곳이 2곳 이상 — 공식 쓰나미 정보가 있으면 1곳",
         f"동아시아 해안 조위(IOC 해수면 감시 — 일본·러시아·부산·사이판): 같은 규칙 ({ioc_tide.FACTOR}배 · {ioc_tide.RUN_MIN}분 · 2곳, 공식 정보가 있으면 1곳)",
         "조위 두 규칙 공통 (2026-11-02): " + tsunami_gate.RULE]
LOCK = threading.Lock()
C = {"kma": (0.0, None, "")}
# SHINDO_KO = {"1": "1", "2": "2", "3": "3", "4": "4", "5-": "5약", "5+": "5강", "6-": "6약", "6+": "6강", "7": "7"}


def km(a, b):  # (위도, 경도)
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    return 6371 * 2 * math.asin(math.sqrt(math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2))


def kma_quakes():
    """기상청 지진 목록 7일 (60초 보관) → [lon, lat, name, mag, int, kind(국내/국외), rem, ts]. 열쇠(kma_key)가 없으면 빈 목록"""
    with LOCK:
        at, rows, err = C["kma"]
        if rows is not None and time.time() - at < 60: return rows, err
    if not kma.conf("kma_key"):
        C["kma"] = (time.time(), [], "기상청 열쇠(kma_key) 없음"); return [], "기상청 열쇠(kma_key) 없음"
    try:
        text = kma.hub_text(kma.T01 + "eqk_list.php", {"tm1": kma.ymd(kma.kst_now(7 * 1440)), "tm2": kma.ymd(kma.kst_now()), "disp": "0", "help": "0"}, "eqk")
        rows, err = kma.parse_eqk(text)["rows"], ""
    except Exception as e:
        rows, err = (C["kma"][1] or []), f"기상청 지진 목록을 받지 못했습니다 ({type(e).__name__})"
    C["kma"] = (time.time(), rows, err)
    return rows, err


# def eew_now():
#     """강진 모니터의 긴급지진속보 (3초 보관)"""
#     at, e = C["eew"]
#     if time.time() - at < 3: return e
#     try: e = jp_quake.eew_at(jp_quake.now_t())
#     except Exception: e = None
#     C["eew"] = (time.time(), e)
#     return e


def kr_tsunami_items(now):
    """한국 기상청 지진해일 특보·정보 (kma.tsunami_state — 60초 보관). 경보·주의보는 발효 중인 동안 늘 목록에 둔다(시각 = 지금, 발표가 바뀌면 새 알림
    — 터미널을 늦게 열어도 뜬다, 일본 쓰나미 알림과 같은 방식). 정보는 발표 뒤 30분 안만. 해제는 알리지 않는다(지도 레이어·알림 띠에만)"""
    st = kma.tsunami_state()
    lvl = st.get("level", -1)
    if not st.get("current") or lvl < 1 or (lvl == 1 and now - (st.get("issued") or 0) > RECENT_S): return []
    r, m = st.get("rec") or {}, st.get("msg") or {}
    where = " · ".join(x for x in (("경보 " + r["warn"]) if r.get("warn") else "", ("주의보 " + r["adv"]) if r.get("adv") else "") if x)
    eq = (r.get("loc") or "") + ((" 규모 " + format(r["mag"], "g")) if r.get("mag") is not None else "")
    ann = m.get("ann") or ""
    body = " · ".join(x for x in (where, eq, ann[:160] + ("…" if len(ann) > 160 else ""), "한국 기상청 " + (st.get("when") or "") + " 발표") if x)
    c = st.get("center") or [None, None]
    return [{"id": "krtsu:" + str(st.get("issued")) + ":" + str(lvl), "kind": "kr_tsunami", "level": 4 if lvl >= 3 else 3 if lvl == 2 else 2, "region": "kr",
             "lat": c[1], "lon": c[0], "ts": int(now) if lvl >= 2 else int(st.get("issued") or now), "title": "한국 기상청 " + (st.get("label") or st.get("kind") or "지진해일 발표"), "body": body}]


def kr_items(now):
    rows, _ = kma_quakes(); out = []
    for lon, lat, name, mag, inten, kind, rem, ts in rows:
        if ts is None or now - ts > RECENT_S or mag is None: continue
        if kind == "국내":
            sea = bool(RE_SEA.search(name or ""))
            if mag < (KR_SEA if sea else KR_LAND): continue
            lvl = 3 if mag >= 5.0 else 2
            out.append({"id": f"kr:{ts}:{name}", "kind": "kr", "level": lvl, "region": "kr", "lat": lat, "lon": lon, "ts": ts,
                        "title": f"한국 지진 규모 {mag:g}" + (" (바다)" if sea else ""), "body": f"{name}" + ((f" · {inten}" if "진도" in inten else f" · 진도 {inten}") if inten else "") + " · 기상청 발표"})
        elif inten:  # 국외 지진인데 국내 진도를 적어 낸 것
            out.append({"id": f"krx:{ts}:{name}", "kind": "kr_foreign", "level": 2, "region": "kr", "lat": lat, "lon": lon, "ts": ts,
                        "title": f"국외 지진 규모 {mag:g} — 국내 영향", "body": f"{name} · 국내 {inten} · 기상청 국외 지진 정보"})
    return out


def jp_items(now):
    out = []
#     e = eew_now()
#     if e and e.get("is_cancel") != "true" and e.get("is_training") != "true" and e.get("origin_time"):
#         ci = (e.get("calcintensity") or "").replace("弱", "-").replace("強", "+")
#         if e.get("alertflg") == "警報" or ci in JP_SHINDO:
#             try: lat, lon = float(e["latitude"]), float(e["longitude"])
#             except (TypeError, ValueError, KeyError): lat = lon = None
#             try: ts = int(jp_quake.parse(e["origin_time"]).timestamp())
#             except Exception: ts = int(now)
#             out.append({"id": f"jpeew:{e.get('report_id')}", "kind": "jp_eew", "level": 3, "region": "jp", "lat": lat, "lon": lon, "ts": ts,
#                         "title": f"일본 긴급지진속보 ({'경보' if e.get('alertflg') == '警報' else '예보'}) · 예상 최대 진도 {SHINDO_KO.get(ci, ci or '?')}",
#                         "body": f"{e.get('region_name') or ''} · M{e.get('magunitude') or '?'} · 깊이 {e.get('depth') or '?'} · 강진 모니터가 받은 기상청 속보"})
    try: jma = jp_quake.layer_jma({}).get("rows") or []
    except Exception: jma = []
    for lon, lat, mag, name, ts, depth, maxi, shindo, prefs, title, en in jma:
        if now - ts > RECENT_S or maxi not in JP_SHINDO: continue
        out.append({"id": f"jpq:{ts}:{name}", "kind": "jp_quake", "level": 3, "region": "jp", "lat": lat, "lon": lon, "ts": ts,
                    "title": f"일본 지진 최대 진도 {shindo} · M{mag:g}", "body": f"{name} · {prefs or ''} · 일본 기상청 발표"})
    try: st = jp_tsunami.tsunami_state()
    except Exception: st = None
    if st and st.get("level", 0) >= 2:
        warn = [a for a in st["areas"] if a["lvl"] >= 2]; top = warn[0]
        east = [a for a in warn if a["code"] in jp_tsunami.EAST_SEA]
        b = st.get("bbox") or [None] * 4
        out.append({"id": f"tsu:{st['key']}", "kind": "jp_tsunami", "level": 4 if top["lvl"] >= 3 else 3, "region": "kr" if east else "jp",
                    "lat": (b[1] + b[3]) / 2 if b[0] is not None else None, "lon": (b[0] + b[2]) / 2 if b[0] is not None else None, "ts": int(now),
                    "title": f"일본 {top['kind']} · {len(warn)}구역" + (" · 동해 쪽 포함" if east else ""),
                    "body": " · ".join(f"{a['name']} {a['height']}" for a in warn[:5]) + (" … " if len(warn) > 5 else "") + " · 일본 기상청 발표"})
    return out


def tide_items(now):
    """한국 해안 조위계 쓰나미 의심 (kr_tide.py). 공식 쓰나미 정보(한국 기상청 지진해일 발표가 먼저, 없으면 일본 기상청 예보 이상)가 나와 있으면 1곳만 넘어도"""
    try: official = bool(tsunami_gate.official())  # 조위계 근거(tsunami_gate)와 같은 판단 — 둘이 엇갈리지 않게
    except Exception: official = False
    over = kr_tide.suspect(official)
    if not over: return []
    hour = time.strftime("%Y%m%d%H", time.localtime(now))
    lat = sum(r["lat"] for r in over) / len(over); lon = sum(r["lon"] for r in over) / len(over)
    return [{"id": f"krtide:{hour}:{'3+' if len(over) >= 3 else len(over)}", "kind": "kr_tide", "level": 3, "region": "kr", "lat": lat, "lon": lon, "ts": int(now),
             "title": f"한국 해안 조위 이상 — 쓰나미 의심 {len(over)}곳" + (" (공식 쓰나미 정보 있음)" if official else ""),
             "body": " · ".join(f"{r['name']} {r['res']:+.0f}cm" for r in over) + " · 근거: " + (over[0].get("basis") or "공식 쓰나미 정보") + " · 국립해양조사원 1분 조위, 우리 계산(공식 아님) — 기상청 지진해일 특보 확인"}]


def ioc_items(now):
    """동아시아 해안 조위계 쓰나미 의심 (ioc_tide.py — IOC 해수면 감시). 규칙은 한국 조위와 같다. 한국 관측소만 넘었으면 대한민국 탭, 아니면 일본 탭으로"""
    try: official = bool(tsunami_gate.official())  # 한국 조위와 같은 판단 (한국 기상청 발표가 먼저, 없으면 일본 기상청)
    except Exception: official = False
    over = ioc_tide.suspect(official)
    if not over: return []
    hour = time.strftime("%Y%m%d%H", time.localtime(now))
    lat = sum(r["lat"] for r in over) / len(over); lon = sum(r["lon"] for r in over) / len(over)
    region = "kr" if all(r["country"] == "한국" for r in over) else "jp"
    names = " · ".join(r["country"] + " " + r["name"] + " " + format(r["res"], "+.0f") + "cm" for r in over[:6]) + (" …" if len(over) > 6 else "")
    return [{"id": "ioctide:" + hour + ":" + ("3+" if len(over) >= 3 else str(len(over))), "kind": "ioc_tide", "level": 3, "region": region, "lat": lat, "lon": lon, "ts": int(now),
             "title": "동아시아 해안 조위 이상 — 쓰나미 의심 " + str(len(over)) + "곳" + (" (공식 쓰나미 정보 있음)" if official else ""),
             "body": names + " · 근거: " + (over[0].get("basis") or "공식 쓰나미 정보") + " · IOC 해수면 감시 1분 자료, 우리 계산(공식 아님) — 일본 기상청·한국 기상청 발표 확인"}]


@router.get("/alerts")
def alerts():
    now = time.time()
    items = []
    for part in (kr_tsunami_items, kr_items, jp_items, tide_items, ioc_items):
        try: items += part(now)
        except Exception: pass
    items.sort(key=lambda x: -x["ts"])
    return {"rules": RULES, "items": items, "now": int(now)}


@router.get("/kr_impact")
def kr_impact():
    rows, err = kma_quakes()
    return {"rows": [{"lon": r[0], "lat": r[1], "name": r[2], "mag": r[3], "int": r[4], "rem": r[6], "ts": r[7]} for r in rows if r[5] == "국외"], "error": err}


# ---------------------------------------------------------------- 한반도 주변: 일본 기상청 진원 ↔ 한국 기상청 진원
KR_BOX = (123.0, 32.0, 132.5, 40.5)  # 서·남·동·북 — 이 안의 일본 기상청 지진만
KR_WEST = 130.2  # 한국 기상청 짝이 없으면 이 경도보다 서쪽(대한해협·한반도 쪽)만 — 규슈·야마구치 내륙의 작은 지진은 한국 탭에 띄우지 않는다 (2026-10-27)


def pair(jrow, krows):
    lon, lat, ts = jrow[0], jrow[1], jrow[4]
    best = None
    for k in krows:
        if k[7] is None or abs(k[7] - ts) > 180: continue
        d = km((lat, lon), (k[1], k[0]))
        if d <= 150 and (best is None or d < best[0]): best = (d, k)
    return best


def layer_kr_jma(q):
    """레이어 '일본 기상청 진원 (한반도 주변)' — 일본 기상청 진원 표지 + 한국 기상청 진원으로 잇는 선"""
    try: jma = jp_quake.layer_jma({}).get("rows") or []
    except Exception: jma = []
    krows, err = kma_quakes()
    feats = []
    for r in jma:
        lon, lat, mag, name, ts, depth, maxi, shindo, prefs, title, en = r
        if not (KR_BOX[0] <= lon <= KR_BOX[2] and KR_BOX[1] <= lat <= KR_BOX[3]): continue
        m = pair(r, krows)
        if not m and lon > KR_WEST: continue
        props = {"b": f"JMA M{mag:g}", "jname": name, "en": en, "jmag": mag, "jdepth": depth if depth is not None else "", "jshindo": f"{shindo} ({prefs})" if prefs else shindo,
                 "ts": ts, "kname": m[1][2] if m else "(한국 기상청 짝 없음)", "kmag": m[1][3] if m else "", "kint": m[1][4] if m else "", "dist": round(m[0]) if m else ""}
        feats.append({"type": "Feature", "properties": props, "geometry": {"type": "Point", "coordinates": [lon, lat]}})
        if m: feats.append({"type": "Feature", "properties": props, "geometry": {"type": "LineString", "coordinates": [[m[1][0], m[1][1]], [lon, lat]]}})
    out = {"type": "FeatureCollection", "features": feats, "every": 60}
    if err: out["note"] = err
    return out


def layer_jp_jma_kr(q):
    """레이어 '기상청 지진 정보 (일본)'에 한국 기상청 국외 지진 정보(국내 영향)를 'kr' 칸으로 붙인다"""
    body = jp_quake.layer_jma(q)
    try: krows, _ = kma_quakes()
    except Exception: krows = []
    foreign = [k for k in krows if k[5] == "국외"]
    cols = list(body.get("cols") or []) + ["kr"]
    rows = []
    for r in body.get("rows") or []:
        lon, lat, ts = r[0], r[1], r[4]
        hit = min(((abs(k[7] - ts), k) for k in foreign if k[7] is not None and abs(k[7] - ts) <= 300 and km((lat, lon), (k[1], k[0])) <= 300), default=None, key=lambda x: x[0])
        k = hit[1] if hit else None
        rows.append(list(r) + [(f"규모 {k[3]:g}" + ((f" · 국내 {k[4]}" if "진도" in k[4] else f" · 국내 진도 {k[4]}") if k[4] else "") + (f" · {k[6]}" if k[6] else "")) if k else ""])
    return dict(body, cols=cols, rows=rows)


LAYERS = {"kr_quake_jma": layer_kr_jma, "jp_jma": layer_jp_jma_kr}
