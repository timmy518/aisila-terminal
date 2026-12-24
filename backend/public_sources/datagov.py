"""Data.gov v4 dataset discovery. Stay on catalog.data.gov and expose public rows only."""
from hashlib import sha256
import re
from urllib.parse import quote_plus

from public_sources.errors import SourceError
from public_sources.labels import day, label
from public_sources.transport import fetch_json


def lookup(query, credential):
    obj = fetch_json("datagov", "/technology/datagov/v4/search", params={"q":query, "per_page":15},
                     auth={"X-Api-Key":credential})
    if not isinstance(obj.get("results"), list):
        raise SourceError("format")
    records = []
    for item in obj["results"][:15]:
        title = label(item.get("title"), 240)
        if not title or item.get("accessLevel") != "public":
            continue
        publisher = item.get("publisher")
        if isinstance(publisher,dict):
            publisher = publisher.get("name")
        publisher = label(publisher)
        slug = label(item.get("slug"))
        k = sha256((title+"|"+publisher+"|"+slug).encode()).hexdigest()[:20]
        if re.fullmatch("[a-z0-9][a-z0-9-]{1,180}",slug):
            url = "https://catalog.data.gov/dataset/" + slug
        else:
            url = "https://catalog.data.gov/?q=" + quote_plus(title)
        records.append({"key":k, "title":title, "url":url, "date":day(item.get("last_harvested_date")),
                        "fields":{"발행기관":publisher, "접근":"공개", "자료 수정일":day(item.get("modified")),
                                  "이동": "목록 상세" if "/?q=" not in url else "목록 제목 검색"}})
    return {"records":records, "caption":"Data.gov · 공개 데이터 목록 · 기준일은 목록 수집일"}
