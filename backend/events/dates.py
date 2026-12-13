"""달력 날짜 변환."""
import re
from datetime import datetime

def _cal_us_date(text):
    """'10/23/2026' -> '2026-10-23'. 날짜가 아니면 ValueError — 달력의 배당은 지급일을 빈칸으로, 분할은 그 줄을 버린다.
    (종목 상세 쪽 _us_date 는 못 읽으면 '' 를 준다. 둘이 같은 이름이던 때는 뒤의 것이 이것을 덮어, 날짜가 빈 분할 줄이 버려지지 않았다)"""
    return datetime.strptime((text or "").strip(), "%m/%d/%Y").date().isoformat()


_iso_day = lambda v: v if isinstance(v, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", v) else ""  # Massive 날짜 칸 확인 (꼴이 다르면 빈칸)
