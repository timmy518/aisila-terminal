"""회의별 금리 구간 확률."""
import math

def _odds(move):
    """회의 전후 금리 차이를 25bp 단위 확률로 바꾼다. 예: +0.05 -> 동결 80%, 25bp 인상 20%"""
    steps = move / 0.25
    low = math.floor(steps)
    label = lambda k: "동결" if k == 0 else f"{abs(k) * 25}bp {'인상' if k > 0 else '인하'}"
    pairs = [(label(low), 1 - (steps - low)), (label(low + 1), steps - low)]
    return [{"label": name, "pct": round(p * 100)} for name, p in sorted(pairs, key=lambda x: -x[1]) if p >= 0.005]


def _range_odds(path, base):
    """회의마다의 인상·인하 확률을 차례로 이어 붙여 목표금리 구간별 확률을 만든다 (CME FedWatch, 인베스팅 금리 모니터와 같은 방식).
    base: 지금 목표금리 구간의 하단."""
    spread = {0: 1.0}  # 지금 구간에서 25bp 몇 칸 움직였는지 -> 확률
    for p in path:
        steps = (p["after"] - p["before"]) / 0.25
        whole = math.floor(steps)
        more = steps - whole  # 한 칸 더 움직일 확률. 예: +0.055%p -> 0칸 78%, 1칸 22%
        moved = {}
        for k, prob in spread.items():
            moved[k + whole] = moved.get(k + whole, 0.0) + prob * (1 - more)
            moved[k + whole + 1] = moved.get(k + whole + 1, 0.0) + prob * more
        spread = moved
        p["ranges"] = [{"lo": round(base + k * 0.25, 2), "hi": round(base + (k + 1) * 0.25, 2), "pct": round(prob * 100, 1)}
                       for k, prob in sorted(spread.items()) if prob >= 0.0005]
