"""일본 쓰나미 발표 상세 조회."""
from coastal.japan.client import HTTP, TSU_DATA
from coastal.japan.state import DETAIL

def detail(name):
    if name in DETAIL: return DETAIL[name]
    body = HTTP.get(TSU_DATA + name, timeout=15).json()
    if len(DETAIL) > 60: DETAIL.pop(next(iter(DETAIL)))
    DETAIL[name] = body
    return body
