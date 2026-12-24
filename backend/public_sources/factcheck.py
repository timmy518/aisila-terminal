"""Return publishers' own ratings, never a computed verdict or claimant profile."""
from hashlib import sha256
import re
from urllib.parse import urlsplit

from public_sources.errors import SourceError
from public_sources.labels import label, day
from public_sources.transport import fetch_json


def _article(value):
    if not isinstance(value, str) or len(value)>600 or re.search(r"[\s\\\x00-\x1f]",value):
        return ""
    try:
        url=urlsplit(value)
    except ValueError:
        return ""
    if (url.scheme!="https" or not re.fullmatch(r"[a-z0-9.-]+\.[a-z]{2,}",url.netloc.lower())
            or url.query or url.fragment or url.path.startswith("//") or ".." in url.path):
        return ""
    return url.geturl()


def lookup(query, credential):
    raw = fetch_json("factcheck","/v1alpha1/claims:search",params={"query":query,"pageSize":8},
                     auth={"X-Goog-Api-Key":credential})
    if not isinstance(raw,dict) or ("claims" in raw and not isinstance(raw["claims"],list)):
        raise SourceError("format")
    by_source = {}
    for claim in raw.get("claims",[])[:8]:
        for review in claim.get("claimReview",[])[:4]:
            publisher = label((review.get("publisher") or {}).get("name"))
            title, rating = label(review.get("title")), label(review.get("textualRating"))
            if not title or not publisher:
                continue
            url = _article(review.get("url"))
            key = sha256((url or publisher+"|"+title).encode()).hexdigest()[:20]
            by_source[key] = {"key":key, "title":title, "url":url, "date":day(review.get("reviewDate")),
                              "fields":{"검증 매체":publisher,"매체의 평가":rating or "미제공",
                                        "주장 날짜":day(claim.get("claimDate")), "언어":label(review.get("languageCode"))}}
    return {"records":list(by_source.values())[:20],"caption":"Google Fact Check Tools · 매체가 표시한 평가와 검증일"}
