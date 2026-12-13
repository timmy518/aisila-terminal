"""기상청 지진해일 통보문 JSON 해석."""
import json

from weather_kr.errors import KmaError
from weather_kr.tsunami.clean import tsu_clean
from weather_kr.tsunami.times import tsu_epoch

def tsu_items(x):
    """통보문 JSON 안에서 발표 한 건씩(tmFc 칸이 있는 dict)을 모은다 — items.item 이 목록이든 dict 하나든"""
    if isinstance(x, dict): return [x] if "tmFc" in x else [y for v in x.values() for y in tsu_items(v)]
    if isinstance(x, list): return [y for v in x for y in tsu_items(v)]
    return []


def parse_tsunami_msgs(text):
    """통보문 JSON → 새것부터 [{tm, kind, reg, ann, rem, ef, loc, mt}]. 자료 없음(resultCode 03)은 빈 목록, 그 밖의 결과 번호는 KmaError"""
    try: body = json.loads(text)
    except ValueError: raise KmaError("통보문 응답이 JSON 이 아닙니다: " + " ".join(str(text).split())[:80]) from None
    head = ((body.get("response") or {}).get("header") or {}) if isinstance(body, dict) else {}
    code = str(head.get("resultCode") or "")
    if code == "03": return []
    if code not in ("", "00"): raise KmaError(("통보문 " + code + " " + str(head.get("resultMsg") or "")).strip())
    out = [{"tm": tsu_epoch(it.get("tmFc")), "kind": tsu_clean(it.get("fcTp")), "reg": tsu_clean(it.get("reg")), "ann": tsu_clean(it.get("ann")), "rem": tsu_clean(it.get("rem")),
            "ef": tsu_epoch(it.get("tmEf")), "loc": tsu_clean(it.get("loc")), "mt": tsu_clean(it.get("mt"))} for it in tsu_items(body)]
    out.sort(key=lambda m: -m["tm"])
    return out
