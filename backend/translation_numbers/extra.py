"""번역에서 추가된 숫자 검사."""
import re

from translation_numbers.digits import digits
from translation_numbers.tolerance import close
from translation_numbers.words import bare_scales


def extra_number(src, lang, s, k):
    persian_year = lang in ("fa", "ps", "ku", "ckb") and re.search(r"(?<!\d)1[34]\d\d(?!\d)", digits(src))
    sv, bare = [v for vals, _, _ in s for v in vals], bare_scales(src, lang)
    src_groups = {int(g) for _, sc, raw in s if raw and not sc for g in re.split(r"[.,   ]", raw) if g.isdigit()}  # 26.10.2026 의 2026 같은 조각
    for x, xs in k:
        if x < 100: continue
        if any(close(x, v, True) for v in sv): continue
        if x == int(x) and int(x) in src_groups: continue
        if persian_year and x == int(x) and 1900 <= x <= 2100: continue  # 이란력 날짜를 양력 연도로 바꿔 쓴 번역 (۱۴۰۵ → 2026년)
        if any(x % (b / 4 if b >= 1e3 else b) == 0 and x / b < 1000 for b in bare): continue  # 원문이 '세 백만'·'pół miliona'(50만)·'полтриллиона'처럼 낱말로 쓴 수
        return False, f"번역의 {x:g} 이 원문에 없음"
    return True, ""
