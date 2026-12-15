"""A metered OpenAlex lookup, with field selection and no author or abstract retrieval."""
import re

from public_sources.errors import SourceError
from public_sources.labels import day, label
from public_sources.papers import DOI
from public_sources.transport import fetch_json


def lookup(query, credential):
    if DOI.fullmatch(query):
        if "|" in query or "," in query:
            raise SourceError("input")
        params = {"filter":"doi:"+query}
    else:
        params = {"search":query}
    data = fetch_json("openalex", "/works", params={**params,"api_key":credential,"per_page":10,
        "select":"id,doi,title,publication_date,type,cited_by_count,is_retracted"})
    if not isinstance(data.get("results"),list):
        raise SourceError("format")
    rows=[]
    for item in data["results"][:10]:
        code=label(item.get("id")).removeprefix("https://openalex.org/")
        title=label(item.get("title"),220)
        if not re.fullmatch(r"W[0-9]{1,16}",code) or not title:
            continue
        doi=label(item.get("doi")).removeprefix("https://doi.org/")
        doi=doi if DOI.fullmatch(doi) else ""
        if DOI.fullmatch(query) and query.casefold()!=doi.casefold():
            continue
        status={True:"철회 표시 있음",False:"철회 표시 없음"}.get(item.get("is_retracted"),"미제공")
        rows.append({"key":code,"doi":doi,"title":title,"date":day(item.get("publication_date")),
                     "url":"https://openalex.org/"+code,
                     "fields":{"OpenAlex":code,"DOI":doi,"유형":label(item.get("type")),
                               "인용 건수":item.get("cited_by_count"),"철회":status}})
    return {"records":rows,"caption":"OpenAlex · 문헌 색인 · 철회 여부는 출판처에서도 확인"}
