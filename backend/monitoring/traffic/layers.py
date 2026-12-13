"""국내 돌발과 공사 레이어."""
from monitoring.config import conf
from monitoring.records import table
from monitoring.traffic.events import its_events
from monitoring.traffic.rows import INCIDENT_COLS, incident_rows

def live_incidents_kr(q):
    """한국 도로의 교통사고 (지금 처리 중인 것). 열쇠(its_kr_key)가 있어야 한다. 사고 지점을 누르면 화면이 가까운 CCTV(cams_kr)를 찾아 틀어 준다"""
    key = conf("its_kr_key")
    if not key: return table(INCIDENT_COLS, [], need="its_kr_key")
    return table(INCIDENT_COLS, incident_rows(its_events(key), True))


def live_roadworks_kr(q):
    """한국 도로의 공사·작업·기상·재난 등 사고 말고의 돌발 상황"""
    key = conf("its_kr_key")
    if not key: return table(INCIDENT_COLS, [], need="its_kr_key")
    return table(INCIDENT_COLS, incident_rows(its_events(key), False))
