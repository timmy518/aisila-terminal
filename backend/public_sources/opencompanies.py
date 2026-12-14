"""Opencorporates candidate names. Never import jurisdiction addresses or directors."""
import re
from urllib.parse import quote

from public_sources.errors import SourceError
from public_sources.labels import label, day
from public_sources.transport import fetch_json


def lookup(query, credential):
    data = fetch_json("opencorporates", "/v0.4/companies/search",
                      params={"q":query,"per_page":10,"api_token":credential})
    raw = data.get("results") or {}
    companies = raw.get("companies")
    if not isinstance(companies, list):
        raise SourceError("format")
    records = []
    for wrapper in companies[:10]:
        obj = wrapper["company"]
        number, code = label(obj.get("company_number")), label(obj.get("jurisdiction_code"))
        title = label(obj.get("name"))
        if (not title or not re.fullmatch("[a-z]{2}(?:_[a-z0-9]{1,10})?",code)
                or not re.fullmatch(r"[\w][\w. -]{0,47}",number)):
            continue
        url = "https://opencorporates.com/companies/"+code+"/"+quote(number, safe="")
        records.append({"key":code+"/"+number, "title":title, "url":url,
                        "date":day(obj.get("incorporation_date")), "jurisdiction":code, "companyNo":number,
                        "fields":{"관할":code, "법인 번호":number,"법인 유형":label(obj.get("company_type")),
                                  "현재 상태":label(obj.get("current_status")), "해산일":day(obj.get("dissolution_date"))}})
    return {"records":records, "caption":"OpenCorporates · 등록 후보와 설립일 · 관할 원등록부 확인 필요"}
