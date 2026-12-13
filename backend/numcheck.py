"""Compare numeric amounts in a headline and its Korean translation."""
from translation_numbers.currency import OTHER_CUR, WON_AMOUNT, WON_SRC
from translation_numbers.extra import extra_number
from translation_numbers.indian import intl_units
from translation_numbers.korean import ko_values
from translation_numbers.missing import missing_number
from translation_numbers.patterns import LINKS
from translation_numbers.source import src_values

__all__ = ["check", "intl_units"]


def check(src, ko, lang):
    src, ko = LINKS.sub(" ", src), LINKS.sub(" ", ko)
    if WON_AMOUNT.search(ko) and not WON_SRC.search(src) and OTHER_CUR.search(src):  # 10-28: 16兆円 → '16조 원', ரூ.13 கோடி → '13억 원' (통화를 원으로 바꿈)
        return False, "통화가 원으로 바뀜"
    s, k = src_values(src, lang), ko_values(ko)
    missing = missing_number(src, ko, lang, s, k)
    if missing:
        return missing
    return extra_number(src, lang, s, k)
