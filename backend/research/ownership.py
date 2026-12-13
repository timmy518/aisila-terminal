"""국내 지분 공시 내역 해석."""
import io
import re
import xml.etree.ElementTree as ET
import zipfile

import requests

from research.dart import dart_request

def dart_ownership_changes(receipt):
    content = bytearray()
    with dart_request("document.xml", rcept_no=receipt, stream=True) as response:
        try:
            for chunk in response.iter_content(65536):
                content.extend(chunk)
                if len(content) > 4 * 1024 * 1024: return {"rows": []}
        except requests.RequestException:
            raise RuntimeError("OpenDART 원문 수신 실패") from None
    if not content.startswith(b"PK"):
        if ET.fromstring(content).findtext("status") == "014": return {"rows": []}
        raise RuntimeError("OpenDART 보고서 원문 조회 실패")
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        xml = archive.getinfo(receipt + ".xml")
        if xml.file_size > 12 * 1024 * 1024: return {"rows": []}
        root = ET.fromstring(archive.read(xml))
    doc = root.find(".//DOCUMENT-NAME")
    code = root.findtext(".//BODY//*[@ACODE='CRP_CD']", "").strip()
    if doc is None or doc.get("ACODE") != "00634" or not re.fullmatch(r"[0-9]{6}", code):
        return {"rows": []}
    rows = []
    for row in root.findall(".//BODY//TABLE-GROUP[@ACLASS='RPT_RSN']/TABLE/TBODY/TR"):
        cells = {cell.get("ACODE") or cell.get("AUNIT"): " ".join("".join(cell.itertext()).split()) for cell in row}
        if not cells.get("RPT_RSN") or "MDF_STK_CNT" not in cells: continue
        price = cells.get("ACI_AMT2", "")
        rows.append({"reason": cells["RPT_RSN"], "date": cells.get("MDF_DM"), "security": cells.get("STR_KND"),
                     "change": cells["MDF_STK_CNT"], "price": price if re.search(r"[^\s()\-]", price) else None})
    return {"stock": code, "rows": rows}
