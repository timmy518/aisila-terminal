"""선박 목록 표시 연결."""
import time

from monitoring.aviation.rows import SANC_SEEN
from monitoring.bounds import bbox
from monitoring.datasets.listings import heavy, sanctions, ship_listed
from monitoring.maritime.records import AIS
from monitoring.maritime.types import ship_kind
from monitoring.records import inside, table

def live_sanctioned(q):
    """제재·감시 목록에 있는 배와 항공기 가운데 지금 위치를 내보내고 있는 것. 배는 선박 흐름(열쇠)이 있어야 잡힌다."""
    now, rows, data = time.time(), [], sanctions()
    for mmsi, s in list(AIS["ships"].items()):
        if "lat" not in s or now - s["t"] > 7200: continue
        hit = ship_listed(mmsi, s.get("imo"))
        if hit and heavy(hit[1]): rows.append([s["lon"], s["lat"], s.get("name") or hit[0], hit[1], "선박", int(s["t"]), hit[2], s.get("dest", ""), str(mmsi)])
    for hexid, (seen, row, hit) in list(SANC_SEEN.items()):
        if now - seen > 1800: SANC_SEEN.pop(hexid, None)
        else: rows.append([row[0], row[1], row[5] or row[8], hit[1], "항공기", int(seen), hit[2], row[8], hexid])
    return table(["lon", "lat", "name", "risk", "what", "ts", "link", "note", "id"], rows, known={"ships": len(data.get("mmsi") or {}) + len(data.get("imo") or {}), "planes": len(data.get("reg") or {})}, stream=AIS["state"])


def live_dark(q):
    """움직이던 배 가운데 1~12시간째 소식이 없는 것의 마지막 자리. 수신소 범위를 벗어난 배도 섞인다 (위성 탐지 자료가 아니다)."""
    now, box, rows = time.time(), bbox(q), []
    for mmsi, s in list(AIS["ships"].items()):
        if "lat" not in s or s.get("sog", 0) < 3 or not 3600 <= now - s["t"] <= 43200: continue
        if not box or inside(s["lon"], s["lat"], box): rows.append([s["lon"], s["lat"], s.get("name", ""), ship_kind(s.get("type")), mmsi, int(s["t"]), s.get("sog", 0), s.get("cog", 0), s.get("dest", "")])
    rows.sort(key=lambda r: -r[5])
    return table(["lon", "lat", "name", "kind", "mmsi", "ts", "sog", "cog", "dest"], rows[:3000], stream=AIS["state"])
