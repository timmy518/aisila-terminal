"""북한 지상관측 자료 해석."""
from weather_kr.clock import epoch
from weather_kr.tables import odd, table
from weather_kr.text import by_space
from weather_kr.values import f, temp, turn

NKO_COLS = ["lon", "lat", "name", "ta", "hm", "ws", "wd", "to", "rn", "vv", "ca", "ps", "ts", "stn"]


def parse_nko(text, nko):
    """북한 기상관측(세계기상통신망으로 들어오는 것): TM STN TA TA_MIN TA_MAX RN WD WS TD HM WC VV CA_TOT CA_MID CT PA PS. 풍향은 10도 단위"""
    rows = []
    for t in by_space(text):
        if len(t) < 17: continue
        at = nko.get(t[1]) or nko.get(str(int(t[1]) % 1000) if t[1].isdigit() else "")
        if not at: continue
        wd = f(t[6])
        wd = None if wd is None else wd * 10
        rows.append([at[0], at[1], at[2], temp(t[2]), f(t[9]), f(t[7]), wd, turn(wd), f(t[5]), f(t[11]), f(t[12]), f(t[16]), epoch(t[0]), t[1]])
    return table(NKO_COLS, rows, note=odd(text, rows))
