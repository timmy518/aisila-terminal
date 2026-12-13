"""기상 관측소 위치 해석."""
import re

from weather_kr.text import by_space
from weather_kr.values import f

RE_KO = re.compile(r"[가-힣]")


def parse_stations(text):
    """지점 정보 글: 'STN LON LAT … 한글 이름 …' → {지점번호: [경도, 위도, 이름]}"""
    out = {}
    for t in by_space(text):
        if len(t) < 4: continue
        lon, lat = f(t[1], -181), f(t[2], -91)
        if lon is None or lat is None or not (-180 <= lon <= 180 and -90 <= lat <= 90): continue
        out[t[0]] = [round(lon, 4), round(lat, 4), next((x for x in t[3:] if RE_KO.search(x)), t[0])]
    return out


def place(stn, *tables):
    for t in tables:
        hit = t.get(stn)
        if hit: return hit
    return None
