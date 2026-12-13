"""가격·거래량·변동성 점수."""
import math

from regional.crypto.percentile import rank


def mean(values):
    return sum(values) / len(values)


def year(values):
    return values[-365:]


def momentum(close):
    m = [close[i] / mean(close[i - 124:i + 1]) - 1 for i in range(124, len(close))]
    return rank(m[-1], year(m))


def volume(close, vol):
    x = [mean(vol[i - 6:i + 1]) / mean(vol[i - 89:i + 1]) * (close[i] / close[i - 7] - 1) for i in range(89, len(close))]
    return rank(x[-1], year(x))


def volatility(close):
    r = [math.log(close[i] / close[i - 1]) for i in range(1, len(close))]
    sd = lambda v: (sum((x - mean(v)) ** 2 for x in v) / (len(v) - 1)) ** 0.5
    rv = [sd(r[i - 29:i + 1]) for i in range(29, len(r))]
    return rank(rv[-1], year(rv), invert=True)
