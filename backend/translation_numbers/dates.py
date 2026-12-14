"""Allow common date and clock conventions in translated text."""
import re


def date_or_time_matches(raw, lang, values, target, integers, has_year, pm):
    # A translation can omit a year, but changing it to another year needs review.
    if re.fullmatch(r"(19|20)\d\d", raw or "") and not has_year:
        return True
    if lang in ("fa", "ps", "ku", "ckb") and re.fullmatch(r"1[34]\d\d", raw or ""):
        if not any(1300 <= n <= 1500 and n == int(n) for n in target):
            return True
    if pm and len(values) == 1:
        value = values[0]
        if value == int(value) and 13 <= value <= 24 and int(value) - 12 in integers:
            return True
    groups = [int(g) for g in re.split(r"[.,\u00a0\u202f ]", raw or "") if g.isdigit()]
    return len(groups) > 1 and all(g in integers or g < 10 for g in groups)
