"""연방기금 금리 전망 구간과 확률 표시."""
import math

from macro.rate_odds import _odds, _range_odds


def summarize_path(path):
    base = math.floor(path[0]["before"] / 0.25 + 1e-6) * 0.25  # 실효금리는 목표 구간 안에 있으므로 내림하면 구간 하단
    _range_odds(path, base)
    for p in path:  # 회의마다: 지금 금리에서 그 회의 뒤까지 누적으로 얼마나 움직일지를 가까운 두 칸으로 나눈 것
        p["odds"] = _odds(p["after"] - path[0]["before"])
        p["before"], p["after"] = round(p["before"], 3), round(p["after"], 3)
    return {"path": path, "base": [round(base, 2), round(base + 0.25, 2)]}
