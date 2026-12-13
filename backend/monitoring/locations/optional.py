"""게시용 제외 지도 목록."""
import csv
import io

from monitoring.cache import cached
from monitoring.http import fetch

def live_gpsjam(q):
    # 게시용에서는 웹 지도 내부 자료를 수집하지 않습니다.
    return {"day": None, "cols": ["h3", "good", "bad"], "rows": []}
    # """GPS 교란이 의심되는 칸 (gpsjam.org의 하루치). 칸은 H3 번호이고 브라우저에서 모양으로 바꾼다."""
    # def make():
    #     day = fetch("https://gpsjam.org/data/manifest.csv").text.strip().splitlines()[-1].split(",")[0]
    #     rows = []
    #     for r in csv.DictReader(io.StringIO(fetch(f"https://gpsjam.org/data/{day}-h3_4.csv", timeout=90).text)):
    #         good, bad = int(r["count_good_aircraft"]), int(r["count_bad_aircraft"])
    #         if good + bad >= 3 and bad / (good + bad) >= 0.02: rows.append([r["hex"], good, bad])
    #     return {"day": day, "cols": ["h3", "good", "bad"], "rows": rows}
    # return cached("gpsjam", 6 * 3600, make)


def live_frontline(q):
    # 게시용에서는 웹 지도 내부 자료를 수집하지 않습니다.
    return {"type": "FeatureCollection", "features": [], "ts": None}
    # """우크라이나 전선 (DeepStateMap이 공개하는 최신 지도). 면만 남기고 좌표를 줄인다."""
    # def make():
    #     def trim(c): return [round(c[0], 3), round(c[1], 3)] if isinstance(c[0], (int, float)) else [trim(x) for x in c]
    #     body = fetch("https://deepstatemap.live/api/history/last", timeout=60).json()
    #     feats = []
    #     for f in body["map"]["features"]:
    #         if f["geometry"]["type"] not in ("Polygon", "MultiPolygon"): continue
    #         name = (f["properties"].get("name") or "").split("///")
    #         label = name[1].strip() if len(name) > 1 else name[0].strip()
    #         feats.append({"type": "Feature", "properties": {"name": label, "kind": "occupied" if "Occupied" in label or "CADR" in label or "Crimea" in label else "liberated" if "Liberated" in label else "other"},
    #                       "geometry": {"type": f["geometry"]["type"], "coordinates": trim(f["geometry"]["coordinates"])}})
    #     return {"type": "FeatureCollection", "features": feats, "ts": body.get("id")}
    # return cached("frontline", 3600, make)
