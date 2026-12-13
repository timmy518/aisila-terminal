"""선박 표시 항목과 선종."""

SHIP_COLS = ["lon", "lat", "cog", "sog", "name", "type", "mmsi", "dest", "ts", "kind", "sanc"]


def ship_kind(code):  # AIS 선종 번호 -> 묶음 이름
    code = int(code or 0)
    return "어선" if code == 30 else "예인·작업선" if code in (31, 32, 33, 52, 53) else "여객선" if 60 <= code <= 69 else "화물선" if 70 <= code <= 79 else "유조선" if 80 <= code <= 89 else "기타"
