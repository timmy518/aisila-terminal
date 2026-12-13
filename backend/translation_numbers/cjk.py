"""중국어·일본어 수치 해석."""
import re

from translation_numbers.combine import merge
from translation_numbers.decimal import num
from translation_numbers.east_asian import CJK_BIG, CJK_SMALL, LATIN_SCALE


def cjk_values(s):
    items, out = [], []
    for m in re.finditer(r"(\d+(?:[.,]\d+)?)\s*([千百十]?)([兆亿億万萬]*)(?:\s*((?i:thousand|million|billion|trillion|bn|mn|tn))\b)?", s):
        v = num(m.group(1), False) * CJK_SMALL.get(m.group(2), 1)
        for c in m.group(3): v *= CJK_BIG[c]
        if m.group(4): v *= LATIN_SCALE[m.group(4).lower()]
        if not (m.group(2) or m.group(3) or m.group(4)) and re.fullmatch(r"\d{2}", m.group(1)) and s[m.end():m.end() + 1] == "年":
            out.append(([v, 2000 + v, 1900 + v], False, ""))  # '19年以降' = 2019년 이후
            continue
        items.append((v, bool(m.group(2) or m.group(3) or m.group(4)), m.start(), m.end()))
    return out + [([v], sc, "") for v, sc in merge(items, plain_tail=0)]
