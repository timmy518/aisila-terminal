"""선박 상세 응답."""
from monitoring.datasets.listings import ship_listed
from monitoring.maritime.records import AIS
from monitoring.records import num

def live_ship(q):
    """배 한 척의 정적 정보와 지나온 길 (AISStream으로 받아 둔 것), 제재·감시 목록에 있는지."""
    mmsi = int(num(q.get("mmsi"), 0))
    s = AIS["ships"].get(mmsi)
    if not s: return {"mmsi": mmsi}
    trail, hit = s.get("trail") or [], ship_listed(mmsi, s.get("imo"))
    return {"mmsi": mmsi, "name": s.get("name"), "imo": s.get("imo"), "call": s.get("call"), "length": s.get("length"), "beam": s.get("beam"), "draught": s.get("draught"), "dest": s.get("dest"),
            "trail": [[trail[i] / 10000, trail[i + 1] / 10000] for i in range(0, len(trail), 3)], "listed": {"name": hit[0], "risk": hit[1], "link": hit[2]} if hit else None}
