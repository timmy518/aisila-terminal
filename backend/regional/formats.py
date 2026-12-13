"""지역 지표 단위·날짜 표기."""
import re

sign = lambda v, digits=2, unit="": ("+" if v > 0 else "") + f"{v:,.{digits}f}{unit}"
cls = lambda v: "up" if v > 0 else "down" if v < 0 else "flat"
usd = lambda v: f"{v / 1e12:,.2f}조 달러" if abs(v) >= 1e12 else f"{v / 1e8:,.0f}억 달러"


def period(text):
    """자료의 기준 시점을 짧게: 202608·2026-08 → 26년 8월, 2026Q2·2026-Q2 → 26년 2분기, 20261008·2026-10-08 → 10/8, 2026-W40 → 40주"""
    day = re.fullmatch(r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})", str(text or ""))
    if day: return f"{int(day[2])}/{int(day[3])}"
    t = str(text or "").replace("-", "").replace("/", "")
    if re.fullmatch(r"\d{4}Q\d", t): return f"{t[2:4]}년 {t[5]}분기"
    if re.fullmatch(r"\d{4}W\d{1,2}", t): return f"{t[2:4]}년 {int(t[5:])}주"
    if re.fullmatch(r"\d{8}", t): return f"{int(t[4:6])}/{int(t[6:8])}"
    if re.fullmatch(r"\d{6}", t): return f"{t[2:4]}년 {int(t[4:6])}월"
    return str(text or "")
