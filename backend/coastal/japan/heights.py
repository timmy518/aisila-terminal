"""일본 쓰나미 높이 표기."""
import re

from coastal.japan.codes import COND_KO
from coastal.japan.values import txt

def height_text(h):
    """예상·관측 높이 → 짧은 글 (표지에 쓴다): '10m超'→'10m+', '5'→'5m', '<0.2'→'<0.2m', '巨大'→'거대'"""
    h = txt(h).strip()
    if not h: return ""
    if h in COND_KO: return COND_KO[h]
    h = h.replace("ｍ", "m").replace("．", ".").replace("超", "+").replace("＜", "<").replace("＞", ">")
    m = re.match(r"^([<>]?)\s*([\d.]+)\s*m?\s*(\+?)$", h)
    if m: return f"{m.group(1)}{m.group(2)}m{m.group(3)}"
    return h


def _num(h):
    m = re.search(r"[\d.]+", h or "")
    try: return float(m.group(0)) if m else None
    except ValueError: return None
