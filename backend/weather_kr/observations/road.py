"""도로 기상 자료 해석."""
from weather_kr.clock import epoch
from weather_kr.tables import odd, table
from weather_kr.text import by_comma
from weather_kr.values import f, temp

ROAD_COLS = ["lon", "lat", "name", "road", "sfs", "tr", "ta", "vs", "hm", "rn", "sd", "ws", "wd", "ts", "stn"]


def parse_road(text):
    """도로기상관측(매분, 전 지점): TM,STN_ID,STN_KO,ROAD_NM,STN_SP,LAT,LON,HT,SFS,TR1,VS,HM,RN_DAY,SD,TA,WD1,WS1,… 그 시각의 자료가 없는 지점(TM=0)은 뺀다"""
    rows = []
    for c in by_comma(text):
        if len(c) < 17 or len(c[0]) < 12: continue
        lat, lon = f(c[5], -91), f(c[6], -181)
        if lon is None or lat is None: continue
        vs = f(c[10])
        rows.append([lon, lat, c[2], c[3], f(c[8]), temp(c[9]), temp(c[14]), None if vs is None else round(vs / 1000, 1), f(c[11]), f(c[12]), f(c[13]), f(c[16]), f(c[15]), epoch(c[0]), c[1]])
    return table(ROAD_COLS, rows, note=odd(text, rows))
