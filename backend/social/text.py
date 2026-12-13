"""소셜 글 정리."""
import html
import re

def _social_text(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(re.sub(r"<br\s*/?>", " ", s or "")))).strip()
