"""선박 수신 기록."""
import json
import time
from array import array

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
        size = p.get("Dimension") or {}
        ship.update(type=p.get("Type") or 0, dest=(p.get("Destination") or "").strip(), name=(p.get("Name") or ship.get("name") or "").strip(), imo=p.get("ImoNumber") or 0, call=(p.get("CallSign") or "").strip(),
                    length=(size.get("A") or 0) + (size.get("B") or 0), beam=(size.get("C") or 0) + (size.get("D") or 0), draught=p.get("MaximumStaticDraught") or 0)
    elif kind == "StaticDataReport":  # 소형선(B급)의 이름과 선종
        a, b = p.get("ReportA") or {}, p.get("ReportB") or {}
        if (a.get("Name") or "").strip(): ship["name"] = a["Name"].strip()
        if b.get("ShipType"): ship["type"] = b["ShipType"]
        if (b.get("CallSign") or "").strip(): ship["call"] = b["CallSign"].strip()
    else:
        if meta.get("latitude") is None or not (-90 <= meta["latitude"] <= 90) or not (-180 <= meta["longitude"] <= 180): return
        now, cog = time.time(), p.get("Cog") or 0
        ship.update(lat=round(meta["latitude"], 4), lon=round(meta["longitude"], 4), cog=round(cog) if cog < 360 else 0, sog=round(min(p.get("Sog") or 0, 99), 1), t=now)
        if meta.get("ShipName"): ship["name"] = meta["ShipName"].strip()
        if kind == "ExtendedClassBPositionReport":
            if p.get("Type"): ship["type"] = p["Type"]
            if (p.get("Name") or "").strip(): ship["name"] = p["Name"].strip()
        trail = ship.get("trail")  # 지나온 길: 2분에 한 점씩, 많아야 45점 (정수 셋씩: 경도·위도×1만, 시각)
        if ship["sog"] >= 1 and (trail is None or now - trail[-1] >= 120):
            if trail is None: trail = ship["trail"] = array("i")
            trail.extend((int(ship["lon"] * 10000), int(ship["lat"] * 10000), int(now)))
            if len(trail) > 135: del trail[:3]
    AIS["count"] += 1
