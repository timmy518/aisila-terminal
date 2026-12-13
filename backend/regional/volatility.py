"""지역 시장 실현 변동성."""
import math

def realized_vol(series, days=20):
    """최근 days일 일간 수익률의 표준편차를 연율로 (%). 변동성 지수가 없는 시장에서 대신 쓴다"""
    c = [x for _, x in series][-(days + 1):]
    if len(c) < days + 1: return None
    r = [math.log(c[i] / c[i - 1]) for i in range(1, len(c))]
    mean = sum(r) / len(r)
    return (sum((x - mean) ** 2 for x in r) / (len(r) - 1)) ** 0.5 * 252 ** 0.5 * 100
