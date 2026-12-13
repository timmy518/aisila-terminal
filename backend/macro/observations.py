"""경제 통계 변화율."""

def _transform(obs, mode):
    if mode == "yoy":  # 발표가 빠진 달이 있어도 어긋나지 않게 날짜로 1년 전 값을 찾는다
        by_date = dict(obs)
        year_ago = lambda d: by_date.get(f"{int(d[:4]) - 1}{d[4:]}")
        return [(d, round((v / year_ago(d) - 1) * 100, 1)) for d, v in obs if year_ago(d)]
    if mode == "mom": return [(d, round((v / obs[i][1] - 1) * 100, 1)) for i, (d, v) in enumerate(obs[1:])]
    if mode == "diff": return [(d, round(v - obs[i][1])) for i, (d, v) in enumerate(obs[1:])]
    return obs
