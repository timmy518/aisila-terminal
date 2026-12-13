"""기상청 지진해일 표지 위치 선택."""
from weather_kr.tsunami.map_bounds import TSU_BOX, TSU_COAST


def display_points(areas, r, cur, lvl):
    pts = [(a["lon"], a["lat"]) for a in areas if a["lvl"] >= 2] or [(a["lon"], a["lat"]) for a in areas]
    if cur and not pts and r.get("lon") is not None and r.get("lat") is not None and TSU_BOX[0] <= r["lon"] <= TSU_BOX[2] and TSU_BOX[1] <= r["lat"] <= TSU_BOX[3]: pts = [(r["lon"], r["lat"])]
    coast = cur and lvl >= 2 and not areas  # 특보인데 해안 구역을 못 찾음(구역 글 꼴을 모름) → 한국 해안(TSU_COAST)을 가운데로, 확대 범위는 진앙(범위 안이면)까지 같이
    if coast: pts = [TSU_COAST[:2], TSU_COAST[2:]] + pts
    return pts, coast
