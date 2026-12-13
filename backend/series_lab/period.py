"""랩 관측 기간 해석."""
import re
from datetime import date

EPOCH = date(1970, 1, 1)


def day_of(text):
    """기간 표기를 1970-01-01부터의 날짜 수로. 2024-05-17, 2024-05, 2024-Q2, 2024-S1, 2024-W07, 2024 를 받는다 (기간의 첫날)."""
    text = str(text).strip()
    m = re.match(r"^(\d{4})(?:-(\d{2})(?:-(\d{2}))?)?$", text)
    if m: return (date(int(m.group(1)), int(m.group(2) or 1), int(m.group(3) or 1)) - EPOCH).days
    m = re.match(r"^(\d{4})-?Q([1-4])$", text)
    if m: return (date(int(m.group(1)), int(m.group(2)) * 3 - 2, 1) - EPOCH).days
    m = re.match(r"^(\d{4})-?[SH]([12])$", text)
    if m: return (date(int(m.group(1)), int(m.group(2)) * 6 - 5, 1) - EPOCH).days
    m = re.match(r"^(\d{4})-?W(\d{2})$", text)
    if m: return (date.fromisocalendar(int(m.group(1)), min(int(m.group(2)), 52), 1) - EPOCH).days
    raise ValueError(f"날짜를 읽지 못함: {text}")
