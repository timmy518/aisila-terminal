"""월물별 내재 금리 조회."""
from macro.contract_months import MONTH_CODE, _next_month
from markets.series import _closes
from markets.spark import yahoo_spark


def monthly_rates(today, meetings):
    months, ym = [], (int(today[:4]), int(today[5:7]))
    end = _next_month(int(meetings[-1][:4]), int(meetings[-1][5:7]))
    while ym <= end:
        months.append(ym)
        ym = _next_month(*ym)
    symbol = lambda y, m: f"ZQ{MONTH_CODE[m - 1]}{y % 100:02d}.CBT"
    raw = yahoo_spark([symbol(y, m) for y, m in months], "5d", "1d")
    implied = {}  # (연, 월) -> 그 달 평균 금리 예상치 = 100 - 선물 가격
    for y, m in months:
        closes = _closes(raw.get(symbol(y, m), {}))
        if closes: implied[(y, m)] = 100 - closes[-1]
    return implied
