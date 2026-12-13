"""조위 관측소별 기준값 계산."""


def calibrate(readings, residual):
    peaks = []
    for t in range(105, len(readings), 2):
        sample = residual(readings[:t + 1])
        if sample:
            peaks.append(max(abs(v) for v in sample))
    if len(peaks) <= 200:
        return None
    peaks.sort()
    return round(peaks[int(0.999 * (len(peaks) - 1))], 1)
