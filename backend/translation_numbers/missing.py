"""번역에서 누락된 숫자 검사."""
import re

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
        if not scaled and re.fullmatch(r"(19|20)\d\d", raw or "") and not ko_years: continue  # 연도를 뺀 번역('26 October 2026' → '10월 26일')은 괜찮다 — 다른 연도로 바꾼 것만 잡는다
        if not scaled and lang in ("fa", "ps", "ku", "ckb") and re.fullmatch(r"1[34]\d\d", raw or "") \
                and not any(1300 <= x <= 1500 and x == int(x) for x in kv): continue  # 이란력 연도(۴ آبان ۱۴۰۵ → 빼거나 양력 2026년으로 바꿔 쓴 번역) — 다른 이란력 연도로 바꾼 것은 잡는다
        if not scaled and pm and len(vals) == 1 and vals[0] == int(vals[0]) and 13 <= vals[0] <= 24 and int(vals[0]) - 12 in ints: continue  # 'alle 20' · 'do 20 sati' → 오후 8시
        groups = [int(g) for g in re.split(r"[.,\u00a0\u202f ]", raw) if g.isdigit()] if raw and not scaled else []
        if len(groups) > 1 and all(g in ints or g < 10 for g in groups): continue  # 날짜·판 번호 (27.10 → 10월 27일 · 26.10.2026)
        return False, f"원문 {vals[0]:g} 이 번역에 없음 (번역 수: {', '.join(f'{x:g}' for x in kv[:6]) or '없음'})"
    return None
