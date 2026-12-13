"""국내 조위 최근 관측값 연결."""
from coastal.korea.clock import kday
from coastal.korea.provider import fetch

def series(code):
    """최근 120분 이상 (자정 바로 뒤면 어제 끝을 이어 붙인다)"""
    rows = fetch(code, kday(), 120)
    if len(rows) < 110:
        rows = fetch(code, kday(1), 120) + rows
    return rows
