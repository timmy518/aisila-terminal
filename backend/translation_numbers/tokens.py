"""원문 수와 단위 후보 읽기."""
import re

from translation_numbers.clock import is_clock_component
from translation_numbers.years import year_candidates
from translation_numbers.decimal import alts
from translation_numbers.patterns import NUM, SYM, WORD
from translation_numbers.suffixes import apply_suffix
from translation_numbers.word_scale import word_scale


def number_tokens(low, cd, table):
    ents = []  # [값들, 큰 단위가 붙었나, 원래 글자, 수 시작, 수 끝, 단위 값, 단위 낱말]
    for m in re.finditer(r"([" + re.escape(SYM) + r"]?)\s*(" + NUM + r")(?:\s*-?\s*(" + WORD + r"\.?(?:\s" + WORD + r")?))?", low):
        raw = m.group(2).strip()
        if is_clock_component(low, m.start(2)):
            continue
        try: vals = alts(raw, cd)
        except ValueError: continue
        word = (m.group(3) or "").strip()
        w1 = word.split()[0].rstrip(".") if word else ""
        attached = word and low[m.end(2):m.start(3)] in ("", "-")  # 127m · 100-M · 17-billion
        before = low[max(0, m.start(2) - 2):m.start(2)]
        years = year_candidates(raw, before, attached, w1)
        if years:
            ents.append([years, False, raw, m.start(2), m.end(2), 1, w1])
            continue
        scale, scaled = word_scale(word, w1, table, m.group(1))
        tail = low[m.end(2):m.end(2) + 3]
        values, scaled, scale = apply_suffix(vals, scale, scaled, m.group(1), attached, w1, tail)
        ents.append([values, scaled, raw, m.start(2), m.end(2), scale, w1])
    return ents
