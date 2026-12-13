"""선박 수신 기록."""
from monitoring.maritime.position import apply_position
from monitoring.maritime.small_craft import apply_report
from monitoring.maritime.static_data import apply_static
import json

AIS = {"ships": {}, "thread": None, "seen": 0.0, "state": "열쇠 없음", "count": 0, "bad": ""}  # AISStream에서 받은 배: MMSI -> 마지막 상태


def _ais_take(text):
    m = json.loads(text)
    if m.get("error"): raise PermissionError("AISStream 요청 거절")
    meta, body = m.get("MetaData") or {}, m.get("Message") or {}
    mmsi = meta.get("MMSI")
    if not mmsi: return
    ship = AIS["ships"].setdefault(mmsi, {"name": (meta.get("ShipName") or "").strip()})
    kind = m.get("MessageType")
    p = body.get(kind) or {}
    if kind == "ShipStaticData":
        apply_static(ship, p)
    elif kind == "StaticDataReport":  # 소형선(B급)의 이름과 선종
        apply_report(ship, p)
    else:
        if not apply_position(ship, meta, p, kind): return
    AIS["count"] += 1
