"""심리 지표 백분위 계산."""

def rank(value, history, invert=False):
    """지금 값이 지난 값들 가운데 어디쯤인가를 0~100으로. invert: 높을수록 공포인 지표 (변동성 등)"""
    h = [x for x in history if x is not None]
    if value is None or len(h) < 30: return None
    score = sum(1 for x in h if x <= value) / len(h) * 100
    return round(100 - score if invert else score)
