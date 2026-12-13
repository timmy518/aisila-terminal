"""뉴스 제목 번역의 숫자 맞춰 보기 (2026-10-27 사용자 "숫자단위는 맞춰봐야할거같은데 영어권뿐만이 아니라 오만나라가 지들나라언어로 숫자단위를 이야기할거아니야").
원문(언어별 큰 수 단위·소수점 습관)과 한국어 번역(조·억·만·천)을 각각 값으로 읽어 견준다:
  ① 원문의 값(10 이상)이 번역에 있어야 한다 (큰 단위가 붙은 값은 3% 안, 그 밖은 같은 값)
  ② 번역에만 있는 큰 값(100 이상)은 원문에 있어야 한다 (원문에 낱말로만 쓴 수를 번역이 지어낸 경우)
  check(src, ko, lang) → (맞음 여부, 사유)"""
from translation_numbers.extra import extra_number
from translation_numbers.missing import missing_number
from translation_numbers.indian import intl_units
from translation_numbers.korean import ko_values
from translation_numbers.patterns import LINKS
from translation_numbers.currency import OTHER_CUR, WON_AMOUNT, WON_SRC
from translation_numbers.source import src_values

def check(src, ko, lang):
    src, ko = LINKS.sub(" ", src), LINKS.sub(" ", ko)
    if WON_AMOUNT.search(ko) and not WON_SRC.search(src) and OTHER_CUR.search(src):  # 10-28: 16兆円 → '16조 원', ரூ.13 கோடி → '13억 원' (통화를 원으로 바꿈)
        return False, "통화가 원으로 바뀜"
    s, k = src_values(src, lang), ko_values(ko)
    missing = missing_number(src, ko, lang, s, k)
    if missing:
        return missing
    return extra_number(src, lang, s, k)
