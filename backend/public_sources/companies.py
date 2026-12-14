"""Company names, registry numbers, dates and status only."""
from base64 import b64encode
import re

from public_sources.errors import SourceError
from public_sources.labels import label, day
from public_sources.transport import fetch_json

REGISTRY = "https://find-and-update.company-information.service.gov.uk/company/"


def lookup(query, credential):
    auth = b64encode((credential + ":").encode("utf8")).decode("ascii")
    raw = fetch_json("companies", "/search/companies", params={"q":query, "items_per_page":10},
                     auth={"Authorization":"Basic " + auth})
    if not isinstance(raw.get("items"), list):
        raise SourceError("format")
    records = []
    for item in raw["items"][:10]:
        number = label(item.get("company_number"))
        title = label(item.get("title"))
        if not title or not re.fullmatch(r"[A-Z0-9]{6,10}", number):
            continue
        records.append({"key":number, "title":title, "url":REGISTRY+number,
                        "date":day(item.get("date_of_creation")),
                        "fields":{"법인 번호":number, "상태":label(item.get("company_status")),
                                  "법인 유형":label(item.get("company_type")),
                                  "해산일":day(item.get("date_of_cessation"))}})
    return {"records":records, "caption":"Companies House · 영국 법인 등록일과 현재 상태"}
