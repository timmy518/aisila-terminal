"""One arXiv ID, one Atom entry. Keep versioned links and descriptive metadata only."""
import re
from xml.etree import ElementTree as ET

from public_sources.errors import SourceError
from public_sources.labels import label, day
from public_sources.papers import DOI
from public_sources.transport import fetch

IDENTIFIER = r"(?:[0-9]{4}\.[0-9]{4,5}|[a-z][a-z0-9-]{1,17}(?:\.[A-Z]{2})?/[0-9]{7})(?:v[1-9][0-9]{0,2})?"


def lookup(query, credential):
    if not re.fullmatch(IDENTIFIER,query):
        raise SourceError("input")
    raw=fetch("arxiv","/api/query",params={"id_list":query, "max_results":1})
    try:
        text=raw.decode("utf-8-sig")
        if re.search(r"<!\s*(?:DOCTYPE|ENTITY)|\x00",text,re.I):
            raise SourceError("format")
        root=ET.fromstring(text)
    except (ET.ParseError,ValueError):
        raise SourceError("format") from None
    item=root.find("{http://www.w3.org/2005/Atom}entry")
    if item is None:
        raise SourceError("missing")
    key=(item.findtext("{*}id") or "").partition("/abs/")[2]
    if not re.fullmatch(IDENTIFIER,key) or query not in (key,re.sub("v[0-9]+$","",key)):
        raise SourceError("format")
    doi=label(item.findtext("{*}doi"))
    doi=doi if DOI.fullmatch(doi) else ""
    fields={"식별자":key,"최초 제출일":day(item.findtext("{*}published")), "DOI":doi}
    return {"caption":"arXiv · 선택한 판본의 수정일",
            "records":[{"key":key,"date":day(item.findtext("{*}updated")),
                        "title":label(item.findtext("{*}title"),220),"doi":doi,"fields":fields,
                        "url":"https://arxiv.org/abs/"+key}]}
