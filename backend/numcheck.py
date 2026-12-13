"""뉴스 제목 번역의 숫자 맞춰 보기 (2026-10-27 사용자 "숫자단위는 맞춰봐야할거같은데 영어권뿐만이 아니라 오만나라가 지들나라언어로 숫자단위를 이야기할거아니야").
원문(언어별 큰 수 단위·소수점 습관)과 한국어 번역(조·억·만·천)을 각각 값으로 읽어 견준다:
  ① 원문의 값(10 이상)이 번역에 있어야 한다 (큰 단위가 붙은 값은 3% 안, 그 밖은 같은 값)
  ② 번역에만 있는 큰 값(100 이상)은 원문에 있어야 한다 (원문에 낱말로만 쓴 수를 번역이 지어낸 경우)
  check(src, ko, lang) → (맞음 여부, 사유)"""
from translation_numbers.digits import digits
from translation_numbers.missing import missing_number
import re
from translation_numbers.indian import intl_units
from translation_numbers.korean import ko_values
from translation_numbers.patterns import LINKS
from translation_numbers.words import bare_scales
from translation_numbers.currency import OTHER_CUR, WON_AMOUNT, WON_SRC
from translation_numbers.source import src_values
from translation_numbers.tolerance import close

def check(src, ko, lang):
    src, ko = LINKS.sub(" ", src), LINKS.sub(" ", ko)
    if WON_AMOUNT.search(ko) and not WON_SRC.search(src) and OTHER_CUR.search(src):  # 10-28: 16兆円 → '16조 원', ரூ.13 கோடி → '13억 원' (통화를 원으로 바꿈)
        return False, "통화가 원으로 바뀜"
    s, k = src_values(src, lang), ko_values(ko)
    missing = missing_number(src, ko, lang, s, k)
    if missing:
        return missing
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
