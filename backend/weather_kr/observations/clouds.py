"""운고와 운량 자료 해석."""
from weather_kr.clock import epoch
from weather_kr.stations_text import place
from weather_kr.tables import odd, table
from weather_kr.text import by_comma
from weather_kr.values import f

CLOUD_COLS = ["lon", "lat", "name", "ca", "ch", "chm", "cht", "ts", "stn"]


def parse_cloud(text, *names):
    """운고·운량(매분, 전 지점): TM, STN, LON, LAT, CH_LOW, CH_MID, CH_TOP, CA_TOT"""
    rows = []
    for c in by_comma(text):
        if len(c) < 8: continue
        lon, lat = f(c[2], -181), f(c[3], -91)
        if lon is None or lat is None: continue
        rows.append([round(lon, 4), round(lat, 4), (place(c[1], *names) or [0, 0, "지점 " + c[1]])[2], f(c[7]), f(c[4]), f(c[5]), f(c[6]), epoch(c[0]), c[1]])
    return table(CLOUD_COLS, rows, note=odd(text, rows))
