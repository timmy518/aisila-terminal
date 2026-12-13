"""항공 지도 행과 보조 출처."""
import time

from monitoring.cache import cached
from monitoring.datasets.listings import sanctions
from monitoring.http import fetch

SANC_SEEN = {}  # 제재 목록에 있는 등록번호로 지금 날고 있는 항공기: 식별번호 -> (본 시각, 줄, 목록의 내용)


def _ac_rows(planes):
    rows, listed = [], sanctions().get("reg") or {}
    for a in planes:
        if a.get("lat") is None or a.get("lon") is None: continue
        alt, reg = a.get("alt_baro"), a.get("r") or ""
        hit = listed.get(reg.replace("-", "").upper()) if reg else None
        row = [round(a["lon"], 4), round(a["lat"], 4), round(a.get("track") or a.get("true_heading") or 0), 0 if alt == "ground" else int(alt or 0), round(a.get("gs") or 0), (a.get("flight") or "").strip(),
               a.get("hex") or "", a.get("t") or "", reg, 1 if (a.get("dbFlags") or 0) & 1 else 0, a.get("squawk") or "", 1 if alt == "ground" else 0, hit[1] if hit else "", int(a.get("seen_pos") or 0)]
        if hit: SANC_SEEN[row[6]] = (time.time(), row, hit)
        rows.append(row)
    return rows


def _circle(lat, lon, r, flip=False):
    """한 점 둘레의 항공기 (반경 최대 250해리). 두 곳(adsb.lol, adsb.fi)에 번갈아 묻고, 안 되면 다른 쪽에 묻는다."""
    lat, lon = round(lat * 2) / 2, round(lon * 2) / 2  # 가까운 요청끼리 같은 캐시를 쓰게 0.5도 격자에 맞춘다
    def make():
        errors, places = [], [("adsb.lol", f"https://api.adsb.lol/v2/point/{lat}/{lon}/{r}"), ("adsb.fi", f"https://opendata.adsb.fi/api/v2/lat/{lat}/lon/{lon}/dist/{r}")]
        for name, url in (places[::-1] if flip else places):
            try:
                body = fetch(url, timeout=15).json()
                return name, _ac_rows(body.get("ac") or body.get("aircraft") or [])
            except Exception as e: errors.append(f"{name} {type(e).__name__}")
        raise RuntimeError(", ".join(errors))
    return cached(f"flights:{lat}:{lon}:{r}", 8, make)
