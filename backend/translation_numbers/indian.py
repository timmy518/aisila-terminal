"""번역 인도식 수 단위."""
import re

from translation_numbers.digits import digits

INDIAN = {"lakh crore": 1e12, "lakh cr": 1e12, "l cr": 1e12, "लाख करोड़": 1e12, "लाख करोड": 1e12, "crores": 1e7, "crore": 1e7, "cr": 1e7, "lakhs": 1e5, "lakh": 1e5, "lacs": 1e5, "lac": 1e5,
          "करोड़": 1e7, "करोड": 1e7, "कोटी": 1e7, "लाख": 1e5, "கோடி": 1e7, "லட்சம்": 1e5, "കോടി": 1e7, "ലക്ഷം": 1e5, "కోట్ల": 1e7, "కోటి": 1e7, "లక్షల": 1e5, "లక్ష": 1e5,
          "কোটি": 1e7, "লাখ": 1e5, "লক্ষ": 1e5, "કરોડ": 1e7, "લાખ": 1e5, "ಕೋಟಿ": 1e7, "ಲಕ್ಷ": 1e5, "ਕਰੋੜ": 1e7, "ਲੱਖ": 1e5, "کروڑ": 1e7, "لاکھ": 1e5}
INDIAN_RE = re.compile(r"(?<!\d)(?<!\d[.,])(\d[\d,]*(?:\.\d+)?)\s?-?\s?(" + "|".join(sorted(map(re.escape, INDIAN), key=len, reverse=True)) + r")(?![A-Za-z])", re.I)


def intl_units(text):
    """모델에 보내기 전에 인도식 단위를 국제 단위로 (10-28: Haiku·Sonnet·제미나이 모두 crore 를 10배로 틀리는 일이 잦아 — 지시문으로도 16개 중 Haiku 7개만 맞음).
    'Rs 1,793 crore' → 'Rs 17.93 billion' · '₹86-crore' → '₹860 million' · '99 lakh' → '9.9 million' · '₹1L cr' → '₹1 trillion' · '4000 करोड़' → '40 billion'.
    원래 제목은 그대로 캐시 열쇠·숫자 검사에 쓴다 (검사기는 crore 를 읽는다)"""
    def rep(m):
        try: v = float(digits(m.group(1)).replace(",", "")) * INDIAN[m.group(2).lower()]
        except (ValueError, KeyError): return m.group(0)
        for unit, size in (("trillion", 1e12), ("billion", 1e9), ("million", 1e6), ("thousand", 1e3)):
            if v >= size: return f"{v / size:.3f}".rstrip("0").rstrip(".") + " " + unit
        return f"{v:g}"
    t = digits(text) if any(c.isdigit() and not c.isascii() for c in text) else text
    return INDIAN_RE.sub(rep, t)
