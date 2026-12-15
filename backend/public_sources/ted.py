"""One EU public procurement notice by publication number, without contacts or narrative."""
from datetime import date
import re

from public_sources.errors import SourceError
from public_sources.labels import day, label
from public_sources.transport import fetch_json

PUBLICATION = r"[0-9]{1,7}-20[0-9]{2}"


def lookup(query,credential):
    if not re.fullmatch(PUBLICATION,query):
        raise SourceError("input")
    seq,year = query.split("-")
    if not int(seq) or int(year)>date.today().year:
        raise SourceError("input")
    fields = ["publication-number","publication-date","notice-title","classification-cpv","form-type"]
    result = fetch_json("ted","/v3/notices/search",post={"query":"publication-number = "+query,
                        "fields":fields,"page":1,"limit":1,"scope":"ALL"})
    items = result.get("notices")
    if result.get("timedOut") or not isinstance(items,list) or len(items)>1:
        raise SourceError("format")
    records = []
    for item in items:
        pub = item.get("publication-number")
        if not isinstance(pub,str) or not re.fullmatch(PUBLICATION,pub) or pub.lstrip("0")!=query.lstrip("0"):
            raise SourceError("format")
        titles = item.get("notice-title",{})
        if not isinstance(titles,dict):
            raise SourceError("format")
        lang = "eng" if "eng" in titles else next((k for k in sorted(titles) if re.fullmatch("[a-z]{3}",k)), "")
        codes = item.get("classification-cpv") or []
        if not isinstance(codes,list):
            raise SourceError("format")
        cpv = sorted({x for x in codes if type(x) is str and re.fullmatch(r"[0-9]{8}",x)})
        records.append({"key":pub,"title":label(titles.get(lang),230) or "TED "+pub,
            "date":day(item.get("publication-date")), "url":"https://ted.europa.eu/en/notice/-/detail/"+pub,
            "fields":{"공고 번호":pub,"유형":label(item.get("form-type")),"표제 언어":lang,
                      "CPV 분류 (최대 12개)":", ".join(cpv[:12])}})
    return {"caption":"TED · 유럽연합 조달 공고 · 금액·상태·정정 여부는 원문 대조","records":records}
