"""기상청 태풍 분석과 예측 경로."""
import re
from datetime import timezone

from weather_kr.clock import epoch
from weather_kr.tables import table
from weather_kr.text import by_space, data_lines
from weather_kr.values import f

TYP_COLS = ["lon", "lat", "name", "kind", "ps", "ws", "rad15", "rad25", "dir", "sp", "loc", "ts", "typ"]


def parse_typ(text, names=None):
    """태풍 정보+예측: FT YY TYP SEQ TMD TYP_TM FT_TM LAT LON DIR SP PS WS RAD15 RAD25 RAD ED15 ER15 LOC… (FT 0 분석, 1 예측. 시각은 UTC)
    → (점 표, 길 GeoJSON). 길은 태풍마다 지나온 길(분석)과 앞으로의 길(가장 새 분석에서 예측들로) 두 줄"""
    names, rows, tracks = names or {}, [], {}
    for l in data_lines(text):
        t = l.split(None, 18)
        if len(t) < 18: continue
        lat, lon = f(t[7], -91), f(t[8], -181)
        if lon is None or lat is None: continue
        fore, typ = t[0] == "1", f"{t[1]}-{t[2]}"
        title = names.get(typ) or f"제{t[2]}호 태풍"
        loc = re.split(r"\s{2,}", t[18].strip())[0] if len(t) > 18 else ""
        ts = epoch(t[6], timezone.utc)
        rows.append([lon, lat, f"{title} {'예측 +' + t[4] + '시간' if fore else '분석'}", "예측" if fore else "분석", f(t[11]), f(t[12]), f(t[13]), f(t[14]), t[9], f(t[10]), loc, ts, title])
        tracks.setdefault(typ, {"title": title, "past": [], "next": []})["next" if fore else "past"].append((ts, [lon, lat]))
    feats = []
    for tr in tracks.values():
        past, nxt = [p for _, p in sorted(tr["past"])], [p for _, p in sorted(tr["next"])]
        if len(past) > 1: feats.append({"type": "Feature", "properties": {"name": tr["title"] + " 지나온 길", "kind": "분석"}, "geometry": {"type": "LineString", "coordinates": past}})
        if nxt and past: feats.append({"type": "Feature", "properties": {"name": tr["title"] + " 예상 진로", "kind": "예측"}, "geometry": {"type": "LineString", "coordinates": past[-1:] + nxt}})
    return table(TYP_COLS, rows, note=""), {"type": "FeatureCollection", "features": feats}


def parse_typ_names(text):
    """태풍 목록: YY SEQ NOW EFF TM_ST TM_ED 이름 영문 … → {'연도-번호': '제N호 태풍 이름'}"""
    out = {}
    for t in by_space(text):
        if len(t) >= 7 and t[0].isdigit() and t[1].isdigit(): out[f"{t[0]}-{t[1]}"] = f"제{t[1]}호 태풍 {t[6]}"
    return out
