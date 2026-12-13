"""세계 국가·경계 자료."""
from monitoring.http import fetch
from monitoring.records import table

# ================================================================ 거의 안 바뀌는 자료 (SETS)
NE = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/"


def _iso(p): return next((p.get(k) for k in ("ISO_A2", "ISO_A2_EH", "WB_A2") if p.get(k) and p.get(k) != "-99"), "")


KO_SHORT = {"KR": "한국", "KP": "북한", "CN": "중국", "TW": "대만", "AU": "호주", "US": "미국", "GB": "영국", "AE": "아랍에미리트", "ZA": "남아프리카공화국", "CD": "콩고민주공화국", "CG": "콩고공화국", "TR": "튀르키예", "CZ": "체코",
            "RU": "러시아", "VN": "베트남", "LA": "라오스", "SY": "시리아", "IR": "이란", "MM": "미얀마", "DO": "도미니카공화국", "CF": "중앙아프리카공화국", "MK": "북마케도니아", "BA": "보스니아 헤르체고비나"}


def build_countries():
    """나라 표: [두 글자 코드, 세 글자 코드, 한글 이름, 영문 이름, 수도 경도, 수도 위도, 인구, 대륙, 수도 이름]. 수도가 없으면 나라 가운데."""
    caps = {}
    for f in fetch(NE + "ne_10m_populated_places.geojson", timeout=120).json()["features"]:
        p = f["properties"]
        if p.get("ADM0CAP") == 1 and p.get("ADM0_A3") not in caps: caps[p["ADM0_A3"]] = (round(p["LONGITUDE"], 3), round(p["LATITUDE"], 3), p.get("NAME_KO") or p.get("NAME"))
    rows = []
    for f in fetch(NE + "ne_50m_admin_0_countries.geojson", timeout=120).json()["features"]:
        p = f["properties"]
        if not _iso(p): continue
        lon, lat, cap = caps.get(p["ADM0_A3"]) or (round(p.get("LABEL_X") or 0, 3), round(p.get("LABEL_Y") or 0, 3), "")
        rows.append([_iso(p), p["ADM0_A3"], KO_SHORT.get(_iso(p)) or p.get("NAME_KO") or p["NAME"], p.get("NAME_EN") or p["NAME"], lon, lat, int(p.get("POP_EST") or 0), p.get("CONTINENT") or "", cap])
    return table(["iso", "a3", "ko", "en", "lon", "lat", "pop", "continent", "capital"], rows)


def build_countries_poly():
    """나라 경계(색을 칠하는 레이어용). 좌표는 소수 둘째 자리까지."""
    def trim(c): return [round(c[0], 2), round(c[1], 2)] if isinstance(c[0], (int, float)) else [trim(x) for x in c]
    body = fetch(NE + "ne_110m_admin_0_countries.geojson", timeout=120).json()
    return {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {"iso": _iso(f["properties"]), "ko": KO_SHORT.get(_iso(f["properties"])) or f["properties"].get("NAME_KO") or f["properties"]["NAME"]},
                                                       "geometry": {"type": f["geometry"]["type"], "coordinates": trim(f["geometry"]["coordinates"])}} for f in body["features"]]}
