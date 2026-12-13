"""국내 지도 실시간 시세 수신 범위."""
import toss
from kmap.state import LIVE, REST_EVERY
from kmap.viewers import _receiving

def _live_info(stocks):
    """화면 상태 줄·점검용: 이 종목들 가운데 토스 실시간 연결로 받는 수 · 현재가 조회 상태 · 지도 전용 줄을 받는 화면이 있나"""
    try: ws = toss.kr_live_codes()
    except Exception: ws = set()
    return {"ws": sum(1 for s in stocks if s["sym"] in ws), "rest": LIVE["state"], "rest_syms": LIVE["rest_syms"], "every": REST_EVERY,
            "polls": LIVE["polls"], "fails": LIVE["fails"], "error": LIVE["error"], "receiving": _receiving()}
