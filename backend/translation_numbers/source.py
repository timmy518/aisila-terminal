"""원문 언어별 숫자 해석."""
from translation_numbers.cjk import cjk_values
from translation_numbers.digits import digits
from translation_numbers.normalize import normalize_text
from translation_numbers.ranges import resolve_ranges
from translation_numbers.scales import COMMA_DECIMAL, SCALE_ALL, SCALE_LANG, UNIT_EXTRA
from translation_numbers.tokens import number_tokens

def src_values(src, lang):
    """원문의 수 → [(읽을 수 있는 값들, 큰 단위가 붙었나, 원래 글자)]"""
    s = digits(src)
    lang = (lang or "en").split("-")[0].lower()
    cd = lang in COMMA_DECIMAL
    table = {**SCALE_ALL, **SCALE_LANG.get(lang, {}), **UNIT_EXTRA}
    if lang in ("zh", "ja"):  # 3兆2000億円 · 1.2万亿 · 23万人 · 3.7億円 · 2万5000人 · $35 billion
        return cjk_values(s)
    low = normalize_text(s, lang)
    ents = number_tokens(low, cd, table)
    return resolve_ranges(low, ents)
