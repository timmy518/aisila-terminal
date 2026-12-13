"""교통정보 요청 전 사용량 반영."""
import time

from traffic_kr.clock import _hour_key, kst
from traffic_kr.errors import QuotaStop
from traffic_kr.ledger import _roll, _save
from traffic_kr.limits import API_KO, STOP_AT, WHAT
from traffic_kr.settings import limit
from traffic_kr.state import LOCK, USE
from traffic_kr.totals import used

def take(use, api=""):
    """부르기 바로 전에: 그 API의 이달 몫이 남았으면 한 건을 세고, 아니면 QuotaStop. use = 'map' | 'nav' | 'cctv', api = 주소의 이름(cctvInfo 등)"""
    name = API_KO.get(api, api or "국가교통정보센터")
    with LOCK:
        _roll()
        now, cap = time.time(), limit()
        until = max(USE["refused_until"], USE["refused_api"].get(api, 0.0))
        if until > now:
            raise QuotaStop(f"국가교통정보센터가 이달 {name} 호출 한도를 넘었다고 답해 쉬는 중입니다 ({max(1, round((until - now) / 60))}분 뒤 한 번 다시 물어봅니다. 증설이 승인됐거나 다음 달이면 그때 풀립니다)")
        share, have = STOP_AT.get(use, 0.99), used(api) if api else USE["calls"]
        if have >= share * cap:
            USE["stopped"][f"{use}:{api}"] = kst("%Y-%m-%d %H:%M")
            raise QuotaStop(f"국가교통정보센터 이달 {name} 호출이 {have:,}건으로 한도 {cap:,}건의 {round(share * 100)}%에 닿아 {WHAT.get(use, use)}을(를) 멈췄습니다 (다음 달 1일에 풀립니다)")
        USE["calls"] += 1
        USE["by"][use] = USE["by"].get(use, 0) + 1
        day = kst("%Y-%m-%d")
        USE["days"][day] = USE["days"].get(day, 0) + 1
        if api:
            USE["api"][api] = USE["api"].get(api, 0) + 1
            hk = _hour_key(); bucket = USE["api_h"].setdefault(hk, {})
            bucket[api] = bucket.get(api, 0) + 1
    _save()
