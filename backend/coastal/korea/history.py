"""국내 조위 기준용 이력 수집."""
import time

from coastal.korea.clock import kday
from coastal.korea.provider import fetch
from coastal.smoothing import med3


def baseline_series(code):
    rows = []
    for back in (2, 1):
        d0 = kday(back)
        for page in range(1, 6):
            try: part = fetch(code, d0, 300, page)
            except Exception: part = []
            rows += part; time.sleep(0.3)
            if len(part) < 300: break
    y = med3([v for _, v in sorted(dict(rows).items())])
    return y
