"""항공 이력 날짜 정렬과 중복 제거."""


def ordered_points(days):
    points, seen = [], set()
    for p in sorted((p for day in days for p in day), key=lambda p: p[0]):
        if int(p[0]) not in seen:
            seen.add(int(p[0])); points.append(p)
    return points
