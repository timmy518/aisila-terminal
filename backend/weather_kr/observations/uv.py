"""자외선 관측 자료 해석."""
from weather_kr.clock import epoch
from weather_kr.stations_text import place
from weather_kr.tables import odd, table
from weather_kr.text import by_space
from weather_kr.values import f

UV_COLS = ["lon", "lat", "name", "uv", "uva", "ts", "stn"]


def parse_uv(text, uv, *names):
    """자외선: TM STN UVB UVA EUV 자외선B지수 자외선A지수 내부온도×2"""
    rows = []
    for t in by_space(text):
        if len(t) < 7 or not t[0].isdigit(): continue
        at = place(t[1], uv, *names)
        if not at: continue
        rows.append([at[0], at[1], at[2], f(t[5]), f(t[6]), epoch(t[0]), t[1]])
    return table(UV_COLS, rows, note=odd(text, rows))
