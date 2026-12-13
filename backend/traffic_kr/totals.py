"""교통정보 월간 사용량 계산."""
from traffic_kr.clock import _seed_hour
from traffic_kr.settings import seed
from traffic_kr.state import USE

def used(api):
    """그 API의 이달 쓴 양 = 옮겨 적은 값 + 그 시각(시 단위, 그 시를 넣는다) 뒤로 센 것 (LOCK 안에서 부른다)"""
    s = seed()
    if api in s:
        try: base = int(s[api])
        except (TypeError, ValueError): base = 0
        h0 = _seed_hour(s)
        return base + sum(c.get(api, 0) for h, c in USE["api_h"].items() if h >= h0)
    return USE["api"].get(api, 0)
