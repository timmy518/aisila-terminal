"""교통정보 호출 중단 기록."""
import time

from traffic_kr.clock import kst
from traffic_kr.ledger import _roll, _save
from traffic_kr.limits import API_KO, REST
from traffic_kr.state import LOCK, USE

def refused(api=""):
    """그쪽이 '월간 한도 초과'라고 답했을 때: 그 API를 한 시간 동안 부르지 않는다 (그 뒤 한 번 다시 묻는다). api가 없으면 모두"""
    with LOCK:
        _roll()
        if api: USE["refused_api"][api] = time.time() + REST
        else: USE["refused_until"] = time.time() + REST
        USE["refused_at"] = kst("%Y-%m-%d %H:%M") + (f" ({API_KO.get(api, api)})" if api else "")
    _save(True)
