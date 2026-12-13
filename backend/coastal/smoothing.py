"""조위 관측값 중앙값 필터."""

def med3(y): return [y[0]] + [sorted(y[i - 1:i + 2])[1] for i in range(1, len(y) - 1)] + [y[-1]] if len(y) >= 3 else list(y)
