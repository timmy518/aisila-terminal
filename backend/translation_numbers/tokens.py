"""원문 수와 단위 후보 읽기."""
import re

from translation_numbers.decimal import alts
from translation_numbers.patterns import NUM, SYM, WORD
from translation_numbers.scales import PHRASES


def number_tokens(low, cd, table):
    ents = []  # [값들, 큰 단위가 붙었나, 원래 글자, 수 시작, 수 끝, 단위 값, 단위 낱말]
    for m in re.finditer(r"([" + re.escape(SYM) + r"]?)\s*(" + NUM + r")(?:\s*-?\s*(" + WORD + r"\.?(?:\s" + WORD + r")?))?", low):
        raw = m.group(2).strip()
        if re.match(r"\d{1,2}:\d{2}", low[m.start(2):m.start(2) + 5]) or (m.start(2) > 0 and low[m.start(2) - 1] == ":"): continue  # 시각 19:00
        if re.match(r"\d{1,2}h(\d{2})?\b", low[m.start(2):m.start(2) + 6]): continue  # 시각 21h · 21h30 (번역은 '오후 9시'로 쓸 수 있다)
        try: vals = alts(raw, cd)
        except ValueError: continue
        word = (m.group(3) or "").strip()
        w1 = word.split()[0].rstrip(".") if word else ""
        attached = word and low[m.end(2):m.start(3)] in ("", "-")  # 127m · 100-M · 17-billion
        before = low[max(0, m.start(2) - 2):m.start(2)]
        if len(raw) == 2 and raw.isdigit() and ((attached and w1 == "s") or before.endswith(("'", "’", "‘")) or before in ("fy", "cy")):
            v = int(raw)  # 70s → 1970년대 · ‘25 → 2025년 · FY27 → 2026~27 회계연도 · CY26 → 2026년
            ents.append([[v, 1900 + v, 2000 + v, 1999 + v], False, raw, m.start(2), m.end(2), 1, w1])
            continue
        scale, scaled = 1, False
        for phrase, val in PHRASES:
            if word.startswith(phrase): scale, scaled = val, True; break
        if not scaled and word:
            if w1 in table: scale, scaled = table[w1], True
            elif m.group(1) and w1 in ("k", "m", "b", "t"): scale, scaled = {"k": 1e3, "m": 1e6, "b": 1e9, "t": 1e12}[w1], True  # $22B · £5m (통화 기호가 있을 때만)
            else:  # 어미가 붙은 단위 (milionu · bilionovou) — 남는 꼬리가 4글자 이하일 때만 (milletvekili 는 국회의원). 인도계 문자는 모음 부호가 글자로 세어져 6까지 (हजारांपार)
                tail_max = 4 if w1.isascii() or re.match(r"[\u0000-ɏͰ-ӿ]", w1) else 6
                stem = next((k for k in sorted(table, key=len, reverse=True) if len(k) >= 4 and w1.startswith(k) and len(w1) - len(k) <= tail_max), None)
                if stem: scale, scaled = table[stem], True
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
