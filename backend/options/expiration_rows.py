"""옵션 계약별 표시 정밀도."""


def option_row(r):
    row = [r[0], round(r[1], 4), round(r[2], 4), round(r[3], 4), int(r[4] or 0), int(r[5] or 0)] + [round(v or 0, d) for v, d in zip(r[6:], (4, 4, 5, 4, 4))]
    return row
