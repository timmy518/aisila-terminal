"""공항 기상 자료 해석."""
from weather_kr.clock import epoch
from weather_kr.tables import odd, table
from weather_kr.text import by_space
from weather_kr.values import f, turn

AMOS_COLS = ["lon", "lat", "name", "vis", "rvr", "ch", "ta", "td", "hm", "ps", "ws", "wd", "to", "gst", "rn", "ts", "stn"]


def parse_amos(text, air):
    """공항기상관측(AMOS) 매분: STN TM L_VIS R_VIS L_RVR R_RVR CH_MIN TA TD HM PS PA RN - - WD02×3 WS02×3 WD10×3 WS10×3 (기온·기압·바람·강수는 0.1 단위, 없음은 -99999). 공항마다 가장 새 줄만"""
    last = {}
    tenth = lambda x, low=-0.5: None if f(x, low) is None else round(f(x, low) / 10, 1)
    for t in by_space(text):
        if len(t) < 27: continue
        at = air.get(t[0])
        if not at or (t[0] in last and last[t[0]][0] >= t[1]): continue
        vis = [v for v in (f(t[2]), f(t[3])) if v is not None]
        rvr = [v for v in (f(t[4]), f(t[5])) if v is not None]
        wd = f(t[21])
        last[t[0]] = (t[1], [at[0], at[1], at[2], min(vis) if vis else None, min(rvr) if rvr else None, f(t[6]), tenth(t[7], -900), tenth(t[8], -900), f(t[9]), tenth(t[10]), tenth(t[24]), wd, turn(wd), tenth(t[25]), tenth(t[12]), epoch(t[1]), t[0]])
    rows = [v[1] for v in last.values()]
    return table(AMOS_COLS, rows, note=odd(text, rows))
