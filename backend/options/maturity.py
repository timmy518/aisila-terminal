"""옵션 잔여 만기 계산."""
from datetime import datetime

from options.ny_time import _ny_ts
from options.sessions import NY_CLOSE

OPT_YEAR = 365 * 86400


def years_remaining(expiry, when):
    day = datetime.strptime(expiry, "%Y-%m-%d").date()
    return (_ny_ts(day, NY_CLOSE) - when) / OPT_YEAR
