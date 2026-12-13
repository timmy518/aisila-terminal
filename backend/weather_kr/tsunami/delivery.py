"""기상청 지진해일 통보문 요청."""
from datetime import datetime, timedelta

from weather_kr.clock import KST
from weather_kr.hub import hub_text
from weather_kr.tsunami.messages import parse_tsunami_msgs
from weather_kr.tsunami.policy import TSU_MSG

def tsunami_messages():
    """통보문 (어제·오늘 발표 — 오늘 기준 3일 전까지만 물을 수 있어 넉넉하다). 24시간 안의 발표가 있을 때만 부른다"""
    now = datetime.now(KST)
    params = {"pageNo": "1", "numOfRows": "30", "dataType": "JSON", "fromTmFc": (now - timedelta(days=1)).strftime("%Y%m%d"), "toTmFc": now.strftime("%Y%m%d")}
    return parse_tsunami_msgs(hub_text(TSU_MSG, params, "tsunami_msg", cap=2_000_000))
