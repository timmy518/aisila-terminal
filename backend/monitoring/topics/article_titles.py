"""기사 주소의 표시 제목."""
import re
from urllib.parse import urlparse

def _slug(url):
    part = next((p for p in reversed(urlparse(url).path.split("/")) if re.search(r"[A-Za-z]{4}", p)), "")
    words = re.sub(r"\.(html?|php|aspx?)$", "", part)
    words = re.sub(r"[-_+]+", " ", re.sub(r"\b\d{5,}\b", " ", words)).strip()
    return (words[:1].upper() + words[1:110]) if len(words) > 12 else urlparse(url).netloc
