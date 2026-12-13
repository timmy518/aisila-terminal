"""번역 수치 비교 오차."""

def close(a, b, scaled):
    if a == b: return True
    return scaled and a > 0 and abs(a - b) / max(a, b) <= 0.03
