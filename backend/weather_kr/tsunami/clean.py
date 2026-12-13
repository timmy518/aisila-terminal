"""기상청 지진해일 발표문 정리와 오류 표시."""
import html
import re
import time

from weather_kr.errors import KmaError

def tsu_clean(v):
    """칸 글 → 한 줄 (주석·꼬리표를 떼고, '-'·빈 칸은 '')"""
    v = re.sub(r"<!\[CDATA\[(.*?)\]\]>", r"\1", str(v or ""), flags=re.S)
    v = " ".join(html.unescape(re.sub(r"<!--.*?-->|<[^>]+>", " ", v, flags=re.S)).split())
    return "" if v in ("-", "--", "null", "None") else v


def tsu_fail(e):
    return time.strftime("%H:%M") + " " + (str(e) if isinstance(e, KmaError) else "받지 못했습니다 (" + type(e).__name__ + ")")
