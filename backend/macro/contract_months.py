"""연방기금 선물 월물 표기."""

MONTH_CODE = "FGHJKMNQUVXZ"  # 선물 월물 코드 (1월~12월)


def _next_month(y, m):
    return (y + 1, 1) if m == 12 else (y, m + 1)
