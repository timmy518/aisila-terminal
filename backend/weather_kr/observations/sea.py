"""연안과 해양 관측 자료 해석."""
from weather_kr.clock import epoch
from weather_kr.tables import odd, table
from weather_kr.text import by_comma
from weather_kr.values import f, temp, turn

SEA_KO = {"B": "해양기상부이", "C": "파고부이", "D": "표류부이", "L": "등표", "N": "조위관측소", "F": "연안방재관측", "G": "파랑계", "J": "기상관측선"}
SEA_COLS = ["lon", "lat", "name", "kind", "tw", "wh", "ws", "wd", "to", "gst", "ta", "pa", "hm", "ts", "stn"]


def parse_sea(text):
    """해양 관측 종합(부이·파고부이·등표·연안방재·기상관측선), 전 지점: 종류,TM,STN,이름,LON,LAT,WH,WD,WS,GST,TW,TA,PA,HM"""
    last = {}
    for c in by_comma(text):
        if len(c) < 14: continue
        lon, lat = f(c[4], -181), f(c[5], -91)
        if lon is None or lat is None: continue
        wd = f(c[7])
        last[c[2]] = [round(lon, 4), round(lat, 4), c[3], SEA_KO.get(c[0], c[0]), temp(c[10]), f(c[6]), f(c[8]), wd, turn(wd), f(c[9]), temp(c[11]), f(c[12]), f(c[13]), epoch(c[1]), c[2]]
    rows = list(last.values())
    return table(SEA_COLS, rows, note=odd(text, rows))
