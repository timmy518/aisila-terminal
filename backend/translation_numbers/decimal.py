"""번역 소수점과 자릿수 구분."""
import re

def alts(text, comma_decimal):
    """그 수로 읽을 수 있는 값들: 언어 습관대로 읽은 값 + (구분자 하나 뒤 세 자리처럼 애매하면) 반대 습관으로 읽은 값.
    예: 스페인어권에서도 '98.729 %'(소수점)·'23,000'(천 단위)처럼 영어식으로 쓰는 매체가 있다 (10-27 실제 뉴스)"""
    out = [num(text, comma_decimal)]
    t = text.replace(" ", "").replace(" ", "").replace(" ", "")
    seps = [c for c in t if c in ".,"]
    if len(seps) == 1 and len(t.split(seps[0])[1]) == 3:
        other = num(text, not comma_decimal)
        if other not in out: out.append(other)
    return out


def num(text, comma_decimal):
    """'1.234,5' · '1,234.5' · '1 234' · '39' → 값. 구분자 뒤가 정확히 세 자리면 그 언어의 천 단위 습관을 따르고, 아니면 소수점으로 본다"""
    t = re.sub(r"(?<=\d)[   ](?=\d{3}\b)", "", text)
    seps = [c for c in t if c in ".,"]
    if not seps: return float(t)
    if "," in seps and "." in seps:
        dec = t.rfind(",") > t.rfind(".") and "," or "."
        return float(t.replace("." if dec == "," else ",", "").replace(",", "."))
    sep = seps[0]
    parts = t.split(sep)
    if len(parts) > 2: return float(t.replace(sep, ""))  # 여러 번 나오면 천 단위
    if len(parts[1]) == 3 and ((sep == "," and not comma_decimal) or (sep == "." and comma_decimal)): return float(t.replace(sep, ""))
    return float(t.replace(",", "."))
