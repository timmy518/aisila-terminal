"""운송 차량 사고 목록."""
import time

from traffic_kr.coordinates import lonlat
from traffic_kr.read import get
from traffic_kr.timestamps import stamp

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
