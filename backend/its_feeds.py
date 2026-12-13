"""국가교통정보센터의 그 밖의 오픈API — 2026-10-17 (사용자: VMS·VSL·재난상황·위험물질 운송차량 사고를 지도와 '사건' 목록에, VSL·교통예측을 길 찾기에).
  도로전광표지(VMS) vmsInfo · 가변형 속도제한표지(VSL) vslInfo · 재난상황정보 disasterInfo · 위험물질 운송차량 사고정보 dangerousCarInfo · 교통예측정보 bypassFCastInfo.
관제 지도의 레이어(atlas.py)와 길 찾기(nav_kr.py)가 같이 쓴다. 전국을 한 번에 받는 것은 몇 분 붙잡아 두고 같이 쓴다(화면을 여럿 열어도 호출은 하나).
호출은 its_quota가 API별로 센다. 열쇠는 secret_vault.get_secret('its_kr_key')로 읽어 주소에 실으므로, 오류 글에 원래 오류(주소가 들어 있다)를 잇지 않는다.
2026-10-17 한 번씩 불러 본 모양:
  VMS 전국 약 3,400줄(전광판 하나에 문구 여러 줄 — messageNo) · VSL 전국 약 3,900곳(좌표 칸이 뒤바뀐 것이 섞여 온다: coordX에 위도) ·
  재난 7일치 약 20건(침수 D03·하천범람 D04·땅꺼짐 D06·화재(산불) D07, 위치는 점 'X Y' 또는 WKT 'POLYGON((…))', 시험 글이 섞임) ·
  위험물질 차량 사고 약 160건(6월 것부터 쌓여 있고, 끝났다는 표시가 없는 옛것이 많다 → 최근 것만) ·
  교통예측은 본선 구간(sectionId)마다 그 구간과 우회도로 링크들의 시간대별 예측 속도 (구간 1·10·30은 있고 60은 없음)."""
import json
import os
import re
import threading
import time
from datetime import datetime, timedelta, timezone

import requests

import its_quota
import secret_vault

URL = "https://openapi.its.go.kr:9443/"
HTTP = requests.Session()
KST = timezone(timedelta(hours=9))
MEM, LOCKS, GUARD = {}, {}, threading.Lock()
ERRORS = {}  # API별 마지막 오류 (상태 화면용 — 열쇠·주소가 없는 글)


class FeedError(RuntimeError):
    """보여도 되는 오류 글 (열쇠·주소가 들어 있지 않다)"""


def _items(body):
    for path in (("body", "items"), ("response", "body", "items"), ("body", "data"), ("data",), ("items",)):
        cur = body
        for p in path: cur = cur.get(p) if isinstance(cur, dict) else None
        if cur is not None:
            if isinstance(cur, dict): cur = cur.get("item") or []
            return cur if isinstance(cur, list) else [cur]
    return []


def get(api, use, params, keep):
    """국가교통정보센터 한 번 (같은 물음은 keep초 붙잡는다) → 항목 목록. 못 받으면 FeedError 또는 its_quota.QuotaStop"""
    mark = (api, tuple(sorted((k, str(v)) for k, v in params.items())))
    hit = MEM.get(mark)
    if hit and time.time() - hit[0] < keep: return hit[1]
    with GUARD: lock = LOCKS.setdefault(mark, threading.Lock())  # 같은 물음끼리만 줄을 세운다 — 다른 구간의 예측은 동시에 받는다 (2026-10-18 길 찾기 빠르게)
    with lock:
        hit = MEM.get(mark)
        if hit and time.time() - hit[0] < keep: return hit[1]
        key = secret_vault.get_secret("its_kr_key")
        if not key: raise FeedError("its_kr_key가 없습니다")
        its_quota.take(use, api)
        try: res = HTTP.get(URL + api, params={"apiKey": key, **params, "getType": "json"}, headers={"User-Agent": "Mozilla/5.0"}, timeout=40)
        except Exception as e:
            ERRORS[api] = f"{time.strftime('%H:%M')} 연결 실패 ({type(e).__name__})"
            raise FeedError(f"국가교통정보센터 연결 실패 ({type(e).__name__})") from None
        if res.status_code != 200:
            if its_quota.is_refusal(res):
                its_quota.refused(api); ERRORS[api] = f"{time.strftime('%H:%M')} 월 한도 초과"
                raise its_quota.QuotaStop(its_quota.REFUSED_TEXT)
            ERRORS[api] = f"{time.strftime('%H:%M')} HTTP {res.status_code}"
            raise FeedError(f"국가교통정보센터 HTTP {res.status_code}")
        try: body = res.json()
        except ValueError:
            ERRORS[api] = f"{time.strftime('%H:%M')} JSON이 아닌 답"
            raise FeedError("국가교통정보센터의 답이 JSON이 아닙니다") from None
        head = body.get("header") or {}
        if str(head.get("resultCode")) == "4001":
            its_quota.refused(api); ERRORS[api] = f"{time.strftime('%H:%M')} 월 한도 초과"
            raise its_quota.QuotaStop(its_quota.REFUSED_TEXT)
        if str(head.get("resultCode", "0")) not in ("0", "", "None"):
            ERRORS[api] = f"{time.strftime('%H:%M')} {head.get('resultCode')} {str(head.get('resultMsg') or '')[:40]}"
            raise FeedError(f"국가교통정보센터 {head.get('resultCode')} {str(head.get('resultMsg') or '')[:40]}")
        items = _items(body)
        now = time.time()
        for old in [k for k, v in MEM.items() if now - v[0] > 7200]: del MEM[old]
        with GUARD:
            for old in [k for k, l in LOCKS.items() if k not in MEM and k != mark and not l.locked()]: del LOCKS[old]
        MEM[mark] = (now, items)
        ERRORS.pop(api, None)
        return items


def _num(v):
    try: return float(v)
    except (TypeError, ValueError): return None


def lonlat(x, y):
    """좌표 두 칸 → (경도, 위도). 칸이 뒤바뀌어 오는 것(VSL)을 바로잡는다. 대한민국 밖이면 None"""
    a, b = _num(x), _num(y)
    if a is None or b is None: return None
    if 33 <= a <= 39 and 124 <= b <= 132: a, b = b, a
    return (round(a, 5), round(b, 5)) if 124 <= a <= 132 and 33 <= b <= 39 else None


def stamp(text):
    """'YYYYMMDDHHMMSS'(또는 앞 12자리) 한국 시각 → 초. 못 읽으면 0"""
    t = re.sub(r"\D", "", str(text or ""))
    for fmt, n in (("%Y%m%d%H%M%S", 14), ("%Y%m%d%H%M", 12), ("%Y%m%d", 8)):
        if len(t) >= n:
            try: return int(datetime.strptime(t[:n], fmt).replace(tzinfo=KST).timestamp())
            except ValueError: continue
    return 0


# ---------------------------------------------------------------- 도로전광표지(VMS)
VMS_COLS = ["lon", "lat", "name", "road", "dir", "msg", "lines", "id"]


INCIDENT_COLS = ["lon", "lat", "name", "kind", "road", "dir", "lanes", "detail", "ts", "until"]  # atlas.py의 돌발 레이어와 같은 칸 ('사건' 목록이 같은 식으로 읽는다)
DIS_KIND = {"D03": "침수", "D04": "하천범람", "D06": "땅꺼짐", "D07": "화재(산불)"}
# 상태 값: 안내문의 차례대로 번호를 붙인 것으로 본다 (내 추정 — 2026-10-17에 받은 D03 침수 한 건이 '6'이었다). 끝난 상태는 지도에서 뺀다
DIS_STATE = {"D03": {"1": "발표", "2": "대치", "3": "해제", "4": "대치해제", "5": "연장", "6": "변경", "7": "변경해제"},
             "D06": {"1": "복구 중", "2": "임시 복구", "3": "복구 완료"}, "D07": {"1": "진화 중", "2": "진화 완료", "3": "산불 외 종료"}}
DIS_STATE["D04"] = DIS_STATE["D03"]
DIS_DONE = {"해제", "대치해제", "변경해제", "복구 완료", "진화 완료", "산불 외 종료"}
DIS_DETAIL = {"D03": {"1": "지하차도 침수 위험"}, "D04": {"1": "하천 홍수경보"}}
LANES_KO = {"1": "통제 없음", "2": "부분 통제", "3": "차로 부분 통제", "4": "전면 통제", "5": "우회 통행", "6": "양방향 교차 통행"}
RE_TEST = re.compile(r"테\W*스\W*트|test", re.I)
RE_NUM = re.compile(r"-?\d+(?:\.\d+)?")


def where(text):
    """위치 글('X Y', 'X Y,X Y,…', 'POLYGON((X Y, …))', 'LINESTRING(…)') → 가운데 점 (경도, 위도)"""
    nums = [float(v) for v in RE_NUM.findall(str(text or ""))]
    pts = [lonlat(nums[i], nums[i + 1]) for i in range(0, len(nums) - 1, 2)]
    pts = [p for p in pts if p]
    if not pts: return None
    return round(sum(p[0] for p in pts) / len(pts), 5), round(sum(p[1] for p in pts) / len(pts), 5)


def disaster_rows(now=None):
    """지금 이어지는 재난 (최근 7일 치를 물어 끝난 것·시험 글을 뺀다, 5분 붙잡음)"""
    now = now or time.time()
    day = lambda t: time.strftime("%Y%m%d", time.gmtime(t + 9 * 3600))
    items = get("disasterInfo", "map", {"category": "D", "eventType": "all", "startDate": day(now - 7 * 86400), "endDate": day(now), "minX": 124, "maxX": 132, "minY": 33, "maxY": 39}, 300)
    rows = []
    for e in items:
        code = str(e.get("eventType") or "")
        at = where(e.get("locationInfo") or e.get("LocationInfo") or e.get("locationGeometry"))
        if not at: continue
        text = " ".join(str(e.get("message") or "").split()); soc = " ".join(str(e.get("socName") or "").split())
        if RE_TEST.search(text) or RE_TEST.search(soc): continue
        status = str(e.get("status") or "").strip()
        state = DIS_STATE.get(code, {}).get(status, status)
        if state in DIS_DONE: continue
        start, end = stamp(e.get("startDate")), stamp(e.get("endDate"))
        if end and end < now: continue
        kind = DIS_KIND.get(code, code or "재난")
        road = " ".join(str(e.get("roadName") or "").split())
        detail = DIS_DETAIL.get(code, {}).get(str(e.get("eventDetailType") or ""), "") or (f"세부 {e.get('eventDetailType')}" if e.get("eventDetailType") else "")
        block = LANES_KO.get(str(e.get("lanesBlockType") or ""), "")
        lanes = " ".join(x for x in (block, str(e.get("lanesBlocked") or "").strip()) if x and x != "None")
        name = " · ".join(x for x in (kind, soc, text) if x)[:140]
        rows.append([at[0], at[1], name, kind, road if road != "null" else "", state, lanes, detail, int(start), int(end)])
    rows.sort(key=lambda r: -r[8])
    return rows


HAZ_RECENT = 2 * 86400  # 끝났다는 표시가 없는 옛 사고가 쌓여 있어 이틀 안의 것만 '지금'으로 본다


def hazmat_rows(now=None):
    """위험물질 운송차량 사고 가운데 지금 처리 중인 것 (5분 붙잡음)"""
    now = now or time.time()
    rows = []
    for e in get("dangerousCarInfo", "map", {}, 300):
        at = lonlat(e.get("xcrdnt"), e.get("ycrdnt"))
        if not at: continue
        start = stamp(e.get("acdntOccrrncDt") or e.get("acndntOccrrncDt"))
        ended = str(e.get("acdntEndAt") or "").upper() == "Y"
        if ended or not start or now - start > HAZ_RECENT: continue
        upd = stamp(e.get("updtDt")) or stamp(e.get("streDt"))
        rows.append([at[0], at[1], "위험물질 운송차량 사고", "위험물질 차량", "", "처리 중" if str(e.get("acdntAt") or "").upper() == "Y" else "확인 중", "", f"연계 번호 {e.get('sntcManageNo')}", int(start), int(upd)])
    rows.sort(key=lambda r: -r[8])
    return rows


def status():
    return {"errors": dict(ERRORS)}
