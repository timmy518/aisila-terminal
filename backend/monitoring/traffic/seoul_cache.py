"""서울 돌발 자료 캐시."""
from monitoring.cache import cached
from monitoring.config import conf
from monitoring.traffic.seoul_data import seoul

def seoul_acc_key():
    """서울 돌발 정보 열쇠: 따로 받은 seoul_acc_key가 있으면 그것, 없으면 seoul_key (2026-10-18 사용자: '서울시 실시간 돌발 정보' 신청 — 열쇠가 다르다)"""
    return conf("seoul_acc_key") or conf("seoul_key")


def seoul_acc_box():
    """AccInfo 원본 {list_total_count, RESULT, row} (2분 붙잡음 — 지도 레이어와 길 찾기의 통제·사고 반영이 같이 쓴다). 열쇠가 없으면 None"""
    key = seoul_acc_key()
    if not key: return None
    return cached("seoul_acc_raw", 120, lambda: seoul(key, "AccInfo", 1, 1000, "xml"))
