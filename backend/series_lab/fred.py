"""랩 FRED 시계열."""
import csv
import io
import re

import requests

from series_lab.observations import series
from series_lab.period import day_of

def src_fred(code):
    """FRED(미국 세인트루이스 연준): 미국과 각국의 금리·물가·환율·지수. 꾸미지 않은 User-Agent로 불러야 바로 응답한다."""
    res = requests.get("https://fred.stlouisfed.org/graph/fredgraph.csv", params={"id": code}, timeout=40)
    rows = list(csv.reader(io.StringIO(res.text)))
    if res.status_code != 200 or len(rows) < 2 or len(rows[0]) < 2 or not re.match(r"^\d{4}-\d{2}-\d{2}$", rows[1][0]): raise LookupError("FRED에 없는 코드")
    days, values = [], []
    for row in rows[1:]:
        try: days.append(day_of(row[0])); values.append(float(row[1]))
        except (ValueError, IndexError):
            if len(days) > len(values): days.pop()  # 값이 비어 있는 날('.')
    if not days: raise LookupError("FRED에 값이 없음")
    return series(f"fred:{code}", code, days, values)
