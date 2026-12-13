"""숫자 없이 적힌 단위 해석."""
import re

from translation_numbers.digits import digits
from translation_numbers.east_asian import CJK_BIG
from translation_numbers.patterns import WORD
from translation_numbers.scales import HUNDRED, SCALE_ALL, SCALE_LANG

def bare_scales(src, lang):
    """원문에 숫자 없이 나온 큰 단위 낱말들의 값 (예: drie miljoen → 1e6)"""
    lang = (lang or "en").split("-")[0].lower()
    table = {**SCALE_ALL, **SCALE_LANG.get(lang, {})}
    found = set()
    if lang in ("zh", "ja"):
        for c in digits(src):
            if c in CJK_BIG: found.add(CJK_BIG[c])
        return found
    words = []
    for w in re.findall(WORD, digits(src).lower()):
        w = w.rstrip(".")
        words.append(w)
        if lang in ("ar", "fa", "ur", "he") and len(w) > 4:  # 앞에 붙은 전치사·관사 (بمليون · والمليار · ومليار · במיליון)
            for pre in ("وبال", "بال", "وال", "ال", "وب", "ب", "ل", "و", "ف", "ك", "ב", "ו", "ה", "ל"):
                if w.startswith(pre) and len(w) - len(pre) >= 4: words.append(w[len(pre):])
    for w in words:
        if w in HUNDRED or w.startswith("сотн"): found.add(100); continue  # 'понад сто років' → 100년 넘은 · 'сотню дронів' → 100기
        if w in table and table[w] >= 1e3: found.add(table[w])
        else:
            stem = next((k for k in sorted(table, key=len, reverse=True) if (len(k) >= 4 and w.startswith(k)) or (len(k) >= 6 and k in w)), None)  # egymillió · Milliardenhilfe
            if stem and table[stem] >= 1e3: found.add(table[stem])
    return found
