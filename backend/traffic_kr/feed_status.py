"""교통정보 수신 상태."""
from traffic_kr.feed_state import ERRORS

def status():
    return {"errors": dict(ERRORS)}
