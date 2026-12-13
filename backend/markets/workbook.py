"""보유 종목 엑셀 해석."""
import io
import re
import xml.etree.ElementTree as ET
import zipfile

def _xlsx_rows(content):
    """xlsx 첫 시트를 행 목록으로 읽는다. xlsx는 XML을 묶은 zip이라 별도 패키지 없이 읽을 수 있다."""
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    book = zipfile.ZipFile(io.BytesIO(content))
    shared = ["".join(t.text or "" for t in si.iter(ns + "t")) for si in ET.fromstring(book.read("xl/sharedStrings.xml")).iter(ns + "si")]
    rows = []
    for row in ET.fromstring(book.read("xl/worksheets/sheet1.xml")).iter(ns + "row"):
        cells = {}
        for c in row.iter(ns + "c"):
            col = 0
            for ch in re.match(r"[A-Z]*", c.get("r", "")).group(): col = col * 26 + ord(ch) - 64  # "C7" -> 3번째 열
            v = c.find(ns + "v")
            if v is not None: cells[col - 1 if col else len(cells)] = shared[int(v.text)] if c.get("t") == "s" else v.text
        rows.append([cells.get(i, "") for i in range(max(cells) + 1)] if cells else [])
    return rows
