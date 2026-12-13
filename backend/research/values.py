"""종목 리서치 숫자·날짜 해석."""
import re

def _num(text):
    """'$1,234.5', '12,345', '(1,200)' 같은 표기를 숫자로. 못 읽으면 None."""
    try: return float(re.sub(r"[,$%\s]", "", str(text)).replace("(", "-").replace(")", ""))
    except ValueError: return None


def _us_date(text):
    """'9/30/2026' -> '2026-09-30', 못 읽으면 '' (종목 상세용 — 달력의 배당·분할은 못 읽으면 ValueError 를 내는 _cal_us_date)"""
    m = re.match(r"(\d{1,2})/(\d{1,2})/(\d{4})", text or "")
    return f"{m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d}" if m else ""


def _raw(block, key):
    v = (block or {}).get(key)
    return v.get("raw") if isinstance(v, dict) else v
