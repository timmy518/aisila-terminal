"""국내 선박 기상 자료 해석."""
from weather_kr.clock import epoch
from weather_kr.tables import odd, table
from weather_kr.text import by_space
from weather_kr.values import f, temp, turn

SHIP_NAMES = {"22003": "기상1호", "1": "기상2000호"}
KSHIP_COLS = ["lon", "lat", "name", "ta", "hm", "ws", "wd", "to", "gst", "pa", "tw", "wh", "rn", "ts", "stn"]


def parse_kship(text):
    """선박기상관측(기상관측선과 배에 단 관측 장비): TM STN LON LAT WD WS WD_INS WS_INS TM TA … HM PA RN TW WH_MAX WH_SIG … 배마다 가장 새 줄만"""
    last = {}
    for t in by_space(text):
        if len(t) < 20: continue
        lon, lat = f(t[2], -181), f(t[3], -91)
        if lon is None or lat is None or (lon == 0 and lat == 0): continue
        if t[1] in last and last[t[1]][0] >= t[0]: continue
        wd = f(t[4])
        last[t[1]] = (t[0], [round(lon, 4), round(lat, 4), SHIP_NAMES.get(t[1], "관측 선박 " + t[1]), temp(t[9]), f(t[14]), f(t[5]), wd, turn(wd), f(t[7]), f(t[15]), temp(t[17]), f(t[19]), f(t[16]), epoch(t[0]), t[1]])
    rows = [v[1] for v in last.values()]
    return table(KSHIP_COLS, rows, note=odd(text, rows))
