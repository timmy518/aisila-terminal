"""서울 돌발 지도 표시."""
import time

from monitoring.cache import cached
from monitoring.records import table
from monitoring.traffic.categories import acc_kind
from monitoring.traffic.coordinates import seoul_point
from monitoring.traffic.rows import INCIDENT_COLS
from monitoring.traffic.seoul_cache import seoul_acc_box, seoul_acc_key
from monitoring.traffic.seoul_http import seoul_raw
from monitoring.warning_records import stamp_kst

def live_seoul_acc(q):
    """서울 시내 돌발 정보 (서울 열린데이터광장 TOPIS 'AccInfo': 사고·공사·행사·집회 등, 2분 붙잡음). 열쇠(seoul_acc_key 또는 seoul_key)가 있어야 한다. 사고 지점을 누르면 가까운 CCTV를 튼다"""
    key = seoul_acc_key()
    if not key: return table(INCIDENT_COLS, [], need="seoul_key")
    if q.get("raw"): return {"cols": [], "rows": [], "raw": seoul_raw(key, "AccInfo", 1, 5, "xml")[:4000]}
    def make():
        box = seoul_acc_box()
        rows, lost, now = [], 0, time.time()
        for r in box.get("row") or []:
            at = seoul_point(r.get("grs80tm_x") or r.get("GRS80TM_X"), r.get("grs80tm_y") or r.get("GRS80TM_Y"))
            if not at: lost += 1; continue
            g = lambda *names: next((str(r[n]).strip() for n in names if r.get(n) not in (None, "")), "")
            code, dcode = g("acc_type", "ACC_TYPE"), g("acc_dtype", "ACC_DTYPE")
            text = " ".join(g("acc_info", "ACC_INFO").split())
            kind = acc_kind(code, text)
            hhmmss = lambda t: (t + "0000")[:6] if len(t) <= 4 else t[:6]  # 시각이 HHMM으로도, HHMMSS로도 온다
            start, end = stamp_kst(g("occr_date", "OCCR_DATE") + hhmmss(g("occr_time", "OCCR_TIME")), "%Y%m%d%H%M%S"), stamp_kst(g("exp_clr_date", "EXP_CLR_DATE") + hhmmss(g("exp_clr_time", "EXP_CLR_TIME")), "%Y%m%d%H%M%S")
            if end and end < now - 600: continue  # 끝난 것
            rows.append([at[0], at[1], " · ".join(x for x in (kind, text) if x)[:140], kind, g("acc_road_code", "ACC_ROAD_CODE", "link_id", "LINK_ID"), "", "", dcode, start, end])
        rows.sort(key=lambda x: -x[8])
        result = box.get("RESULT") or {}
        return table(INCIDENT_COLS, rows, lost=lost, total=box.get("list_total_count"), note="" if rows else f"읽은 돌발 정보가 없습니다: {result.get('CODE', '')} {result.get('MESSAGE', '')}".strip())
    return cached("seoul_acc", 120, make)
