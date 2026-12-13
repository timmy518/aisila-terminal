"""기상청 지진해일 발표 XML 해석."""
import re
import xml.etree.ElementTree as ET

from weather_kr.tsunami.clean import tsu_clean
from weather_kr.tsunami.times import tsu_epoch
from weather_kr.values import f

TSU_FIELDS = {"msgKo": "msg", "flagLocal": "local", "tmIssue": "issued", "eqkTm": "eq", "eqkMag": "mag", "eqkDepth": "depth", "eqkLoc": "loc", "eqkLat": "lat", "eqkLon": "lon",
              "wrnHighLoc": "warn", "wrnLowLoc": "adv", "relHighLoc": "warn_off", "relLowLoc": "adv_off"}


def parse_tsunami(text):
    """지진해일정보 XML → (기록 목록 — 새 발표부터, 기록이 없을 때 응답이 한 말). 기록: msg·local·issued(초)·eq(초)·mag·depth·loc·lat·lon·warn·adv·warn_off·adv_off"""
    body, infos = re.sub(r"^\s*<\?xml[^>]*\?>", "", str(text or "")).strip(), []
    try:
        for node in ET.fromstring(body).iter("info"):
            kids = {c.tag: c.text or "" for c in node}
            infos.append(kids or (node.text or ""))
    except ET.ParseError:  # 꼴이 깨진 응답(이스케이프 안 된 & 같은 것)이면 칸 이름으로 뽑는다
        for inner in re.findall(r"<info\b[^>]*>(.*?)</info>", body, re.S):
            kids = {m.group(1): m.group(2) for m in re.finditer(r"<([A-Za-z]\w*)\b[^>]*>(.*?)</\1>", inner, re.S)}
            infos.append(kids or inner)
    recs, said = [], ""
    for x in infos:
        if not isinstance(x, dict):
            said = said or tsu_clean(x)[:140]
            continue
        r = {name: tsu_clean(x.get(tag)) for tag, name in TSU_FIELDS.items()}
        r.update(issued=tsu_epoch(r["issued"]), eq=tsu_epoch(r["eq"]), local=r["local"].upper() == "Y", mag=f(r["mag"]), depth=f(r["depth"]), lat=f(r["lat"], -91), lon=f(r["lon"], -181))
        if r["issued"] or r["msg"]: recs.append(r)
    recs.sort(key=lambda x: -x["issued"])
    if not recs and not said: said = "읽은 자료가 없습니다: " + " ".join(body.split())[:140]
    return recs, said
