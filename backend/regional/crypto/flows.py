"""디파이라마 자금 추이."""
from datetime import datetime, timezone

from regional.cards import thin
from regional.formats import sign, usd
from regional.http import get
from regional.memo import memo


def flow(name, key, url, pick, tip):
    pts = memo(key, 3600, lambda: [(datetime.fromtimestamp(int(x["date"]), timezone.utc).strftime("%Y%m%d"), pick(x)) for x in get(url, timeout=20).json()][-400:])
    month = (pts[-1][1] / pts[-31][1] - 1) * 100 if len(pts) > 30 else 0
    return [{"name": name, "value": usd(pts[-1][1]), "note": f"30일 {sign(month, 1, '%')}", "dir": (month > 0) - (month < 0), "tip": tip, "spark": [round(v / 1e9, 2) for _, v in thin(pts[-180:], 3)]}]
