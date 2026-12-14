"""Legal entities only. Preserve jurisdiction and LEI registration status separately."""
import re

from public_sources.errors import SourceError
from public_sources.labels import label, day
from public_sources.transport import fetch_json

LEI = re.compile("[A-Z0-9]{18}[0-9]{2}")


def lookup(query, credential):
    code = query.upper()
    by_id = LEI.fullmatch(code)
    path = "/api/v1/lei-records"
    if by_id:
        body = fetch_json("gleif", path+"/"+code)
        items = [body["data"]]
    else:
        body = fetch_json("gleif", path, params={"filter[entity.legalName]":query, "page[size]":10})
        items = body["data"]
    if not isinstance(items, list):
        raise SourceError("format")
    rows = []
    for obj in items[:10]:
        info = obj["attributes"]
        k = label(info["lei"])
        entity, reg = info["entity"], info["registration"]
        if not LEI.fullmatch(k) or (by_id and k != code):
            continue
        if entity.get("category") == "SOLE_PROPRIETOR":
            continue
        title = label(entity["legalName"]["name"])
        if not title:
            continue
        rows.append({"key":k, "title":title, "url":"https://search.gleif.org/#/record/"+k,
                     "date":day(reg.get("lastUpdateDate")), "fields":{
                        "LEI":k, "관할":label(entity.get("jurisdiction")),
                        "법인 상태":label(entity.get("status")), "LEI 상태":label(reg.get("status")),
                        "갱신 기한":day(reg.get("nextRenewalDate"))}})
    return {"records":rows, "caption":"GLEIF · 법인 식별자 · 등록 정보 갱신일"}
