"""종목 개요의 공매도 항목."""
from research.values import _raw


def short_interest(stats):
    return {"pctFloat": _raw(stats, "shortPercentOfFloat"), "shares": _raw(stats, "sharesShort"), "prior": _raw(stats, "sharesShortPriorMonth"),
              "days": _raw(stats, "shortRatio"), "date": _raw(stats, "dateShortInterest")}
