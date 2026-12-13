"""시정과 현천 자료 해석."""
from weather_kr.clock import epoch
from weather_kr.stations_text import place
from weather_kr.tables import odd, table
from weather_kr.text import by_space
from weather_kr.values import f

def ww_ko(code):
    """현천 번호 → 말 (기상청 안내: 0~2 맑음, 4 연무, 10 박무, 30 안개, 40~42 비, 50~59 안개비, 60~68 비, 71~76 눈)"""
    if code is None: return ""
    c = int(code)
    return "맑음" if c <= 2 else "연무" if c == 4 else "박무" if c == 10 else "안개" if 30 <= c < 40 else "비" if 40 <= c <= 42 or 60 <= c <= 68 else "안개비" if 50 <= c <= 59 else "눈" if 70 <= c <= 79 else f"현천 {c}"


VIS_COLS = ["lon", "lat", "name", "vis", "wx", "ww", "ts", "stn"]


def parse_vis(text, *names):
    """시정·현천(매분, 전 지점): TM STN LON LAT S VIS1 VIS10 WW1 WW15. 시정은 m → km"""
    rows = []
    for t in by_space(text):
        if len(t) < 9: continue
        lon, lat = f(t[2], -181), f(t[3], -91)
        vis = f(t[6]) if f(t[6]) is not None else f(t[5])
        if lon is None or lat is None or vis is None: continue
        ww = f(t[7]) if f(t[7]) is not None else f(t[8])
        rows.append([round(lon, 4), round(lat, 4), (place(t[1], *names) or [0, 0, "지점 " + t[1]])[2], round(vis / 1000, 1), ww_ko(ww), ww, epoch(t[0]), t[1]])
    return table(VIS_COLS, rows, note=odd(text, rows))
