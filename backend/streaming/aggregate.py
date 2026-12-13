"""4시간 봉 집계."""


def four_hour_bars(rows):
    merged = []
    for t, o, h, l, c, v in rows:
        start = t - t % 14400
        if merged and merged[-1][0] == start: merged[-1][2:] = [max(merged[-1][2], h), min(merged[-1][3], l), c, merged[-1][5] + v]
        else: merged.append([start, o, h, l, c, v])
    return merged
