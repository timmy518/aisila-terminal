"""Tradytics 기준 거래일."""
from datetime import datetime

from options.ny_time import _ny_now
from options.trading_days import _us_step


def session_date(as_of, last):
    day = (as_of or last)[:10]
    try: session = datetime.strptime(day, "%Y-%m-%d").date()
    except ValueError: session = _us_step(_ny_now().date(), -1)
    return session
