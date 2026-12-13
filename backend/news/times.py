"""기사 게시 시각."""
import re
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

from markets.hours import KST

def _parse_date(text, lang):
    text = (text or "").strip()
    try:
        if re.match(r"\d{4}-\d{2}-\d{2}", text): dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
        else: dt = parsedate_to_datetime(re.sub(r"([+-]\d{2}):(\d{2})$", r"\1\2", text))
    except Exception:
        return None
    if dt.tzinfo is None: dt = dt.replace(tzinfo=KST if lang == "ko" else timezone.utc)  # 시간대 표기가 없을 때
    return dt.timestamp()
