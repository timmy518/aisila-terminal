"""회의 전후 금리 경로 계산."""
import calendar

from macro.contract_months import _next_month
from macro.indicators import INDICATOR


def meeting_path(meetings, implied):
    meeting_months = {(int(d[:4]), int(d[5:7])) for d in meetings}
    path, rate = [], None  # rate: 직전 회의 뒤 금리
    for d in meetings:
        y, m, day = int(d[:4]), int(d[5:7]), int(d[8:10])
        days_in_month, own, following = calendar.monthrange(y, m)[1], implied.get((y, m)), _next_month(y, m)
        if own is None: break
        if following not in meeting_months and following in implied:
            after = implied[following]  # 다음 달에 회의가 없으면 그 달 선물이 곧 회의 뒤 금리
            before = rate if rate is not None else (own * days_in_month - after * (days_in_month - day)) / day
        else:
            if rate is None:  # 첫 회의인데 다음 달에도 회의가 있을 때 (12월 → 1월): 회의 전 금리를 따로 구한다
                prev = (y - 1, 12) if m == 1 else (y, m - 1)
                if prev in implied: rate = implied[prev]  # 직전 달에는 남은 회의가 없으므로 그 달 선물이 곧 회의 전 금리
                else: rate = (INDICATOR.get() or {}).get("effr")  # 직전 달 선물이 이미 만기면 실제 기준금리(FRED)
            if rate is None or days_in_month <= day: break
            before = rate  # 이번 달 선물(월 평균)에서 회의 뒤 금리를 푼다
            after = (own * days_in_month - before * day) / (days_in_month - day)
        path.append({"date": d, "before": before, "after": after})
        rate = after
    if not path: raise RuntimeError("선물 가격으로 금리 경로를 계산하지 못함")
    return path
