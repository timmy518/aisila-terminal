"""국가교통정보센터 사용량 관리.

관제 등 외부 요청을 보내는 쪽에서 take를 먼저 호출한다.
월별 기록은 traffic_kr.ledger, 용도 및 API별 기준은 traffic_kr.limits,
운영자가 입력한 사용량의 합산은 traffic_kr.totals에서 처리한다.
"""
from traffic_kr.cooldown import refused
from traffic_kr.debit import take
from traffic_kr.errors import QuotaStop, REFUSED_TEXT
from traffic_kr.refusal import is_refusal
from traffic_kr.settings import limit, seed
from traffic_kr.summary import status
from traffic_kr.totals import used

__all__ = [
    "QuotaStop",
    "REFUSED_TEXT",
    "is_refusal",
    "limit",
    "refused",
    "seed",
    "status",
    "take",
    "used",
]
