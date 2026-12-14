"""Keep both readings for an abbreviated unit without a currency symbol."""
import re

from translation_numbers.word_scale import SHORT

MONETARY = {**SHORT, "bn": 1e9, "mn": 1e6, "tn": 1e12}


def apply_suffix(values, scale, scaled, currency, attached, first, tail):
    if not scaled and not currency and attached and first in SHORT:
        # 100m can mean 100 metres or 100 million.
        factor = SHORT[first]
        return values + [v * factor for v in values], True, factor
    if not scaled and currency:
        match = re.match(r"(bn|mn|tn|k|m|b|t)\b", tail)
        if match:
            scale, scaled = MONETARY[match.group(1)], True
    return [v * scale for v in values], scaled, scale if scaled else 1
