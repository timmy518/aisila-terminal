"""일본 쓰나미 구역 도형 검사."""

def _valid_area(area):
    """잘못된 좌표 하나가 전체 구역의 표시와 자동 확대를 막지 않도록 구역별로 걸러낸다."""
    def number(x):
        return type(x) in (int, float) and -180 <= x <= 180

    box = area.get("bbox")
    if not (isinstance(box, list) and len(box) == 4 and all(map(number, box))):
        return False
    west, south, east, north = box
    if not (120 <= west < east <= 155 and 20 <= south < north <= 47):
        return False

    def point(p):
        return (isinstance(p, list) and len(p) == 2 and all(map(number, p))
                and west <= p[0] <= east and south <= p[1] <= north)

    lines = area.get("lines")
    return (isinstance(area.get("name"), str) and bool(area["name"]) and point(area.get("label"))
            and isinstance(lines, list) and bool(lines)
            and all(isinstance(line, list) and len(line) >= 2 and all(map(point, line))
                    and any(p != line[0] for p in line[1:]) for line in lines))
