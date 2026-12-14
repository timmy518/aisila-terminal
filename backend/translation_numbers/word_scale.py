"""Read a scale phrase, an exact unit or an inflected form of a scale word."""
import re

from translation_numbers.scales import PHRASES

SHORT = {"k": 1e3, "m": 1e6, "b": 1e9, "t": 1e12}


def word_scale(word, first, table, currency):
    for phrase, value in PHRASES:
        if word.startswith(phrase):
            return value, True
    if not word:
        return 1, False
    if first in table:
        return table[first], True
    if currency and first in SHORT:
        return SHORT[first], True
    # Longer tails are allowed in scripts that count vowel signs separately.
    limit = 4 if first.isascii() or re.match(r"[\u0000-ɏͰ-ӿ]", first) else 6
    for stem in sorted(table, key=len, reverse=True):
        if len(stem) >= 4 and first.startswith(stem) and len(first) - len(stem) <= limit:
            return table[stem], True
    return 1, False
