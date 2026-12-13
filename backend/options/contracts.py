"""OCC 옵션 계약 코드 해석."""
import re
from datetime import date

RE_OCC = re.compile(r"^([A-Z]+)(\d{2})(\d{2})(\d{2})([CP])(\d{8})$")  # 옵션 종목 코드: 기초자산 + 만기(YYMMDD) + 콜/풋 + 행사가×1000


def _opt_key(root, yy, mm, dd, side, strike):
    """계약 열쇠 (뿌리, 만기 YYYY-MM-DD, C/P, 행사가) — 출처끼리 맞춰 볼 때 쓴다. 행사가는 소수 셋째 자리로 맞춘다"""
    expiry = "20" + yy + "-" + mm + "-" + dd
    if not re.fullmatch(r"20[0-9]{2}-[0-9]{2}-[0-9]{2}", expiry):
        return None
    try:
        date.fromisoformat(expiry)
    except ValueError:
        return None
    return (root, expiry, side, round(strike, 3))


def _opt_parse_occ_symbol(text):
    """'AAPL261218C00345000' · 'O:AAPL261218C00345000' · 'AAPL  261218C00345000' → 계약 열쇠 (못 읽으면 None)"""
    m = RE_OCC.match(str(text or "").replace("O:", "", 1).replace(" ", ""))
    return _opt_key(m.group(1), m.group(2), m.group(3), m.group(4), m.group(5), int(m.group(6)) / 1000) if m else None
