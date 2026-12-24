"""US non-profit entity search and annual extracts without addresses or officers."""
import re
from public_sources.errors import SourceError
from public_sources.labels import label
from public_sources.observations import number
from public_sources.transport import fetch_json

API = "/nonprofits/api/v2/"
SITE = "https://projects.propublica.org/nonprofits/organizations/"


def _id(value):
    digits = str(value).replace("-","")
    return digits.zfill(9) if re.fullmatch("[0-9]{1,9}",digits) else ""


def _money(value):
    amount = number(value)
    return "미공시" if amount is None else f"{amount:,.0f} USD"


def _summary(query):
    obj = fetch_json("nonprofit", API+"organizations/"+query+".json")
    org = obj["organization"]
    if _id(org.get("ein")) != query:
        raise SourceError("format")
    rows = []
    for item in obj["filings_with_data"][:12]:
        period = str(item.get("tax_prd"))
        if not re.fullmatch(r"(?:19|20)[0-9]{2}(?:0[1-9]|1[0-2])",period):
            continue
        rows.append({"key":query+"-"+period+"-"+str(item.get("formtype","")), "title":label(org.get("name")),
                     "date":period[:4]+"-"+period[4:], "url":SITE+query,
                     "fields":{"EIN":query,"총수입":_money(item.get("totrevenue")),
                               "기능별 총지출":_money(item.get("totfuncexpns")),
                               "기말 자산":_money(item.get("totassetsend"))}})
    return {"records":rows, "caption":"ProPublica Nonprofit Explorer · 회계기간 종료 월 · IRS 공개 신고분"}


def lookup(query, credential):
    if re.fullmatch("[0-9]{2}-?[0-9]{7}",query):
        return _summary(_id(query))
    body = fetch_json("nonprofit", API+"search.json", params={"q":query})
    records = []
    if not isinstance(body.get("organizations"),list):
        raise SourceError("format")
    for item in body["organizations"][:15]:
        key = _id(item.get("ein"))
        title = label(item.get("name"))
        if key and title:
            records.append({"key":key,"date":"","title":title,"url":SITE+key,"entityId":key,
                            "fields":{"EIN":key,"주":label(item.get("state")), "분류":label(item.get("ntee_code"))}})
    return {"records":records, "caption":"ProPublica Nonprofit Explorer · 미국 비영리 법인"}
