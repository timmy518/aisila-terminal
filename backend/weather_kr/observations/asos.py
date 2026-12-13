"""종관기상관측 자료 해석."""
from weather_kr.clock import epoch
from weather_kr.tables import odd, table
from weather_kr.text import by_space
from weather_kr.values import f, temp, turn

ASOS_COLS = ["lon", "lat", "name", "ta", "td", "hm", "ws", "wd", "to", "ps", "rn", "rnday", "sd", "vs", "ca", "tg", "ts", "stn"]


def parse_asos(text, stn):
    """종관기상관측(ASOS) 매시, 전 지점 (고정폭). 앞 22칸과 끝에서 센 자리(시정 -14, 지면온도 -10, 전운량 -21)를 쓴다. 풍향은 10도 단위, 시정은 10m 단위"""
    rows = []
    for t in by_space(text):
        if len(t) < 40: continue
        at = stn.get(t[1])
        if not at: continue
        wd, vs = f(t[2]), f(t[-14])
        wd = None if wd is None else wd * 10
        rows.append([at[0], at[1], at[2], temp(t[11]), temp(t[12]), f(t[13]), f(t[3]), wd, turn(wd), f(t[8]), f(t[15]), f(t[16]), f(t[21]), None if vs is None else round(vs / 100, 1),
                     f(t[-21]) if len(t) == 46 else None, temp(t[-10]), epoch(t[0]), t[1]])
    return table(ASOS_COLS, rows, note=odd(text, rows))
