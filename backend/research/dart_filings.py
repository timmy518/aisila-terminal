"""OpenDART 공시 페이지."""
import re
from datetime import datetime, timedelta

from markets.hours import KST
from research.dart import dart_request
from research.dart_codes import DART_CODES

def load_dart_filings(sym, page, *, ownership=False):
    codes = DART_CODES.get()
    if not codes: raise RuntimeError("OpenDART 고유번호 조회 실패")
    corp = codes.get(sym[:6])
    if not corp: return {"source": "dart", "unmapped": True, "rows": [], "pages": 0}
    today = datetime.now(KST).date()
    filters = {"pblntf_detail_ty": "D002", "last_reprt_at": "Y"} if ownership else {}
    data = dart_request("list.json", **filters, corp_code=corp, bgn_de=(today - timedelta(days=364)).strftime("%Y%m%d"),
                        end_de=today.strftime("%Y%m%d"), sort="date", sort_mth="desc", page_no=page, page_count=40).json()
    status = data.get("status")
    if status == "013": return {"source": "dart", "rows": [], "pages": 0}
    if status != "000": raise RuntimeError("OpenDART 공시 목록 조회 실패")
    rows = []
    for item in data["list"]:
        receipt, date = item["rcept_no"], item["rcept_dt"]
        if not re.fullmatch(r"[0-9]{14}", receipt) or not re.fullmatch(r"[0-9]{8}", date): continue
        rows.append({"filed": f"{date[:4]}-{date[4:6]}-{date[6:]}", "title": item["report_nm"], "by": item["flr_nm"],
                     "link": f"https://dart.fss.or.kr/dsaf001/main.do?rcpNo={receipt}"})
        if ownership: rows[-1]["receipt"] = receipt
    return {"source": "dart", "rows": rows, "pages": int(data["total_page"])}
