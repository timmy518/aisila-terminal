"""OpenDART 상장사 고유번호."""
import io
import re
import xml.etree.ElementTree as ET
import zipfile

from markets.cache import Cache
from research.dart import dart_request

def load_dart_codes():
    content = dart_request("corpCode.xml").content
    codes = {}
    with zipfile.ZipFile(io.BytesIO(content)) as archive, archive.open("CORPCODE.xml") as xml:
        for _, row in ET.iterparse(xml, events=("end",)):
            if row.tag != "list": continue
            stock, corp = row.findtext("stock_code", "").strip(), row.findtext("corp_code", "").strip()
            if re.fullmatch(r"[0-9]{6}", stock) and re.fullmatch(r"[0-9]{8}", corp):
                codes[stock] = corp
            row.clear()
    if not codes: raise ValueError("OpenDART 상장회사 코드 목록이 비어 있습니다")
    return codes


DART_CODES = Cache("OpenDART 고유번호", load_dart_codes, 86400)
