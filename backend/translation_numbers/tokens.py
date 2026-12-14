"""원문 수와 단위 후보 읽기."""
import re

from translation_numbers.clock import is_clock_component
from translation_numbers.years import year_candidates
from translation_numbers.decimal import alts
from translation_numbers.patterns import NUM, SYM, WORD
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
        if not scaled and not m.group(1) and attached and w1 in ("k", "m", "b", "t"):
            # 통화 기호 없이 숫자에 붙은 k·m·b·t (127m barrels · 120k seats · 95m youths · P100-M) — 100m(미터)일 수도 있어 두 값을 다 후보로
            mult = {"k": 1e3, "m": 1e6, "b": 1e9, "t": 1e12}[w1]
            ents.append([vals + [v * mult for v in vals], True, raw, m.start(2), m.end(2), mult, w1])
            continue
        if not scaled and m.group(1):  # $22B 처럼 붙여 쓴 것
            tail = low[m.end(2):m.end(2) + 3]
            mm = re.match(r"(bn|mn|tn|k|m|b|t)\b", tail)
            if mm: scale, scaled = {"k": 1e3, "m": 1e6, "b": 1e9, "t": 1e12, "bn": 1e9, "mn": 1e6, "tn": 1e12}[mm.group(1)], True
        ents.append([[v * scale for v in vals], scaled, raw, m.start(2), m.end(2), scale if scaled else 1, w1])
    return ents
