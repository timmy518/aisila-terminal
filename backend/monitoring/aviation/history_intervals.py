"""항공 이력의 구간 경계."""


def split_intervals(points):
    legs, cur = [], []
    for p in points:
        if cur and (p[4] & 2 or p[0] - cur[-1][0] > 1800):  # 항적 파일의 '새 구간' 표시이거나 30분 넘게 끊겼으면 다른 비행
            legs.append(cur); cur = []
        cur.append(p)
    if cur: legs.append(cur)
    return legs
