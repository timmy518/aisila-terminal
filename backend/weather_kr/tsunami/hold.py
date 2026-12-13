"""기상청 지진해일 특보 유지와 해제."""
from weather_kr.tsunami.levels import tsu_level
from weather_kr.tsunami.state import TSU

def tsu_hold(recs):
    """새로 받은 최근 발표로 붙잡아 둘 특보를 고친다: 경보·주의보(단계 2 이상)면 그것을 붙잡고, 해제(단계 0)면 놓는다. 정보(단계 1)는 붙잡은 것을 그대로 둔다"""
    r, h = (recs or [None])[0], TSU.get("hold")
    if not r or (h and r["issued"] < h["issued"]): return
    lvl = tsu_level(r)
    if lvl >= 2: TSU["hold"] = dict(r)
    elif lvl == 0: TSU["hold"] = None
