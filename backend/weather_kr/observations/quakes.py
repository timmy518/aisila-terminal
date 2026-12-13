"""기상청 지진 목록 자료 해석."""
import re

from weather_kr.clock import KST, epoch
from weather_kr.tables import table
from weather_kr.text import data_lines
from weather_kr.values import f

EQK_COLS = ["lon", "lat", "name", "mag", "int", "kind", "rem", "ts"]
RE_SHAKE = re.compile(r"^(최대진도\s*)?[ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩIVX]+(\(.*\))?$")


def parse_eqk(text):
    """지진 목록: TP TM_FC SEQ TM_EQK MT LAT LON LOC,INT,REM,COR  (TP 3 국내 지진 통보, 2 국외 지진 정보)"""
    rows, records, held = [], [], ""
    for l in data_lines(text):  # 참고사항 안에서 줄이 바뀌기도 한다: '='로 끝날 때까지가 한 건
        held = (held + " " + l.strip()).strip()
        if held.endswith("="): records.append(re.sub(r",\s*=$", "", held)); held = ""
    for rec in records:
        head, _, rest = rec.partition(",")
        t = head.split(None, 7)
        if len(t) < 8: continue
        lat, lon = f(t[5], -91), f(t[6], -181)
        if lon is None or lat is None: continue
        cells, shake = [c.strip() for c in rest.rsplit(",", 1)[0].split(",")], []  # 진도, 참고사항 (맨 끝의 수정사항은 뗀다). 진도 칸 안에도 쉼표가 있다: '최대진도 Ⅳ(충남),Ⅲ(전북)'
        while cells and RE_SHAKE.match(cells[0]): shake.append(cells.pop(0))
        rows.append([lon, lat, t[7].strip(), f(t[4]), ", ".join(shake), {"3": "국내", "2": "국외"}.get(t[0], t[0]), ", ".join(c for c in cells if c)[:240], epoch(t[3], KST, "%Y%m%d%H%M")])
    rows.sort(key=lambda r: -r[-1])
    return table(EQK_COLS, rows, note="")
