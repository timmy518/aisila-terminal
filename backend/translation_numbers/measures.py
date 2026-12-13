"""번역 도량형 환산 대상."""
import re

from translation_numbers.decimal import alts
from translation_numbers.digits import digits
from translation_numbers.patterns import NUM
from translation_numbers.scales import COMMA_DECIMAL


IMPERIAL = {"feet", "foot", "ft", "mile", "miles", "mph", "pound", "pounds", "lb", "lbs", "ounce", "ounces", "oz", "gallon", "gallons", "inch", "inches", "yard", "yards",
            "fahrenheit", "°f"}  # 번역이 미터법으로 바꿔 쓰는 단위 — 이 수는 견주지 않는다 ('mi'는 포르투갈어 백만이라 뺐다)


def imperial_values(src, lang):
    imp = set()  # 10 feet → 3m · 35 miles → 56km: 번역이 미터법으로 바꿔 쓸 수 있는 수 (원문 쪽에서만 봐준다 — 번역에 그대로 남겨도 맞다)
    for m in re.finditer(r"(" + NUM + r")\s*-?\s*(" + "|".join(sorted(map(re.escape, IMPERIAL), key=len, reverse=True)) + r")\b", digits(src).lower()):
        try: imp.update(alts(m.group(1).strip(), (lang or "en").split("-")[0].lower() in COMMA_DECIMAL))
        except ValueError: pass
    return imp
