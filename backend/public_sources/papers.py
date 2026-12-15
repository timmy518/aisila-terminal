"""Bibliographic data for public works. Do not return author profiles or abstracts."""
import re
from urllib.parse import quote

from public_sources.errors import SourceError
from public_sources.labels import label
from public_sources.transport import fetch_json

DOI = re.compile(r"10\.[0-9]{4,9}/[-._;()/:a-zA-Z0-9]+")
QUERY = r"(?:10\.[0-9]{4,9}/[-._;()/:a-zA-Z0-9]+|[^\W_][\w .:,\-()’+&]{2,94})"


def _first(values):
    return label(values[0]) if isinstance(values,list) and values else ""


def crossref(query, credential):
    filters = {"filter":"doi:"+query} if DOI.fullmatch(query) else {"query.title":query}
    doc=fetch_json("crossref","/works",params={
        **filters, "rows":10,"select":"DOI,title,published,publisher,type,container-title,is-referenced-by-count",
    })
    items=doc["message"]["items"]
    if not isinstance(items,list):
        raise SourceError("format")
    records=[]
    for item in items[:10]:
        doi=label(item.get("DOI"))
        title=_first(item.get("title"))
        if not title or not DOI.fullmatch(doi):
            continue
        parts=(item.get("published",{}).get("date-parts") or [[]])[0]
        date="-".join(f"{int(n):02d}" for n in parts[:3] if n is not None)
        records.append({"key":doi.lower(),"doi":doi,"title":title,"date":date,
                        "url":"https://doi.org/"+quote(doi,safe="/"),
                        "fields":{"DOI":doi,"발행처":label(item.get("publisher")),
                                  "수록지":_first(item.get("container-title")),
                                  "유형":label(item.get("type")), "인용 건수":item.get("is-referenced-by-count")}})
    return {"records":records,"caption":"Crossref · 공개 서지 정보 · 출판일 기준"}
