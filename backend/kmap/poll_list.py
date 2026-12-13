"""국내 지도 보조 조회 종목."""
import toss
from kmap.state import LIVE
from kmap.viewers import _viewing

def _rest_want():
    """현재가로 조회할 지도 종목 {코드 6자리: Yahoo 꼴} — 실시간 연결에 구독돼 받는 중인 종목은 뺀다 (연결이 조용하거나 끊겼으면 kr_live_codes 가 비어 전부)"""
    try: ws = toss.kr_live_codes()
    except Exception: ws = set()
    out = {}
    for idx in _viewing():
        for _, sym in LIVE["syms"].get(idx) or []:
            if sym[:6] not in ws: out[sym[:6]] = sym
    return out
