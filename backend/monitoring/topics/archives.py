"""공개 기사 집계 파일 읽기."""
import io
import zipfile

from monitoring.http import fetch
from monitoring.records import stamp
from monitoring.topics.article_titles import _slug

# ================================================================ 분쟁·사건
GD = {"events": {}, "files": set(), "thread": None, "seen": 0.0, "last": ""}  # GDELT 15분 파일에서 추린 사건들
GD_KIND = {"14": "시위", "17": "강압", "18": "폭력", "19": "교전", "20": "대량 폭력"}


def _gd_file(name):
    res = fetch(f"http://data.gdeltproject.org/gdeltv2/{name}.export.CSV.zip", timeout=40)
    with zipfile.ZipFile(io.BytesIO(res.content)) as z: text = z.read(z.namelist()[0]).decode("utf-8", "replace")
    for line in text.splitlines():
        c = line.split("\t")
        if len(c) < 61 or c[28] not in GD_KIND or c[51] not in ("3", "4") or not c[56] or not c[57]: continue
        GD["events"][c[60] + c[52]] = [round(float(c[57]), 3), round(float(c[56]), 3), _slug(c[60]), GD_KIND[c[28]], stamp(c[59], "%Y%m%d%H%M%S"), c[60], c[52], c[6].title(), c[16].title(), int(c[31] or 0)]
