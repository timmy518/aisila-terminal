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
import time


from traffic_kr.feed_errors import FeedError
from traffic_kr.feed_state import ERRORS
from traffic_kr.read import get
from traffic_kr.coordinates import lonlat, where
from traffic_kr.timestamps import stamp
from traffic_kr.tables import INCIDENT_COLS, VMS_COLS
from traffic_kr.incident_codes import DIS_DETAIL, DIS_DONE, DIS_KIND, DIS_STATE, LANES_KO, RE_TEST

# ---------------------------------------------------------------- 도로전광표지(VMS)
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
