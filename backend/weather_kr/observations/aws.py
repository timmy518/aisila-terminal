"""자동기상관측 자료 해석."""
from weather_kr.clock import epoch
from weather_kr.stations_text import place
from weather_kr.tables import odd, table
from weather_kr.text import by_comma
from weather_kr.values import f, temp, turn

AWS_COLS = ["lon", "lat", "name", "ta", "hm", "ws", "wd", "to", "rn15", "rn60", "rnday", "ps", "td", "ts", "stn"]


def parse_aws(text, stn, sfc=None):
    """방재기상관측(AWS) 매분, 전 지점: TM,STN,WD1,WS1,WDS,WSS,WD10,WS10,TA,RE,RN15,RN60,RN12H,RNDAY,HM,PA,PS,TD"""
    rows, miss = [], 0
    for c in by_comma(text):
        if len(c) < 18: continue
        at = place(c[1], stn, sfc or {})
        if not at: miss += 1; continue
        wd, ws = f(c[6]), f(c[7])
        if ws is None: wd, ws = f(c[2]), f(c[3])
        rows.append([at[0], at[1], at[2], temp(c[8]), f(c[14]), ws, wd, turn(wd), f(c[10]), f(c[11]), f(c[13]), f(c[16]), temp(c[17]), epoch(c[0]), c[1]])
    return table(AWS_COLS, rows, miss=miss or None, note=odd(text, rows))
