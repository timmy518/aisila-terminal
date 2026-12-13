"""종목 평가 지표와 배당 항목."""
from research.values import _raw


def valuation_fields(detail, stats, fin):
    return {
        "pe": _raw(detail, "trailingPE"), "forwardPe": _raw(detail, "forwardPE"), "eps": _raw(stats, "trailingEps"), "epsGrowth": _raw(fin, "earningsGrowth"),
        "revenue": _raw(fin, "totalRevenue"), "revenueGrowth": _raw(fin, "revenueGrowth"), "dividendYield": _raw(detail, "dividendYield"), "dividendRate": _raw(detail, "dividendRate"),
        "beta": _raw(detail, "beta"), "floatShares": _raw(stats, "floatShares"),
    }
