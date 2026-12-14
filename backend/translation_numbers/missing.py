"""번역에서 누락된 숫자 검사."""
import re

from translation_numbers.dates import date_or_time_matches
from translation_numbers.digits import digits
from translation_numbers.measures import imperial_values
from translation_numbers.tolerance import close


def missing_number(src, ko, lang, s, k):
    kv = [v for v, _ in k]
    ints = {round(v) for v in kv if v == int(v)} | {int(g) for g in re.findall(r"\d+", digits(ko))}  # '2026.10.27' 처럼 이어 쓴 날짜의 조각도
    ko_years = any(1900 <= x <= 2100 and x == int(x) for x in kv)
    pm = "오후" in ko or "밤 " in ko or "저녁" in ko
    imp = imperial_values(src, lang)
    for vals, scaled, raw in s:
        if max(vals) < 10 and not scaled: continue
        if any(close(v, x, scaled or xs) for v in vals for x, xs in k): continue
        if not scaled and any(v in imp for v in vals): continue
        if not scaled and date_or_time_matches(raw, lang, vals, kv, ints, ko_years, pm):
            continue
        return False, f"원문 {vals[0]:g} 이 번역에 없음 (번역 수: {', '.join(f'{x:g}' for x in kv[:6]) or '없음'})"
    return None
