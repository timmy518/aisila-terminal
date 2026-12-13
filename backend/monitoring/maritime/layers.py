"""선박 지도 자료 병합."""
import threading
import time

from credential_tags import _key_tag
from monitoring.bounds import bbox
from monitoring.cache import cached
from monitoring.config import conf
from monitoring.datasets.listings import heavy, ship_listed
from monitoring.maritime.finland import _finland_ships
from monitoring.maritime.records import AIS
from monitoring.maritime.stream import _ais_run
from monitoring.maritime.supplement import web_ships
from monitoring.maritime.types import SHIP_COLS, ship_kind
from monitoring.records import inside, num, table

def live_ships(q):
    """배의 위치. 열쇠 없이는 핀란드 근해(Digitraffic)뿐이고, aisstream_key가 있으면 전 세계 흐름을 받아 둔다."""
    key, box, now, rows = conf("aisstream_key"), bbox(q), time.time(), {}
    AIS["seen"] = now
    if key and _key_tag(key) != AIS["bad"] and not AIS["thread"]:
        AIS["thread"] = threading.Thread(target=_ais_run, args=(key,), daemon=True)
        AIS["thread"].start()
    try:
        for r in cached("ships_fi", 60, _finland_ships): rows[r[6]] = r
    except Exception: pass
    for mmsi, s in list(AIS["ships"].items()):
        if "lat" in s and now - s["t"] < 5400: rows[mmsi] = [s["lon"], s["lat"], s.get("cog", 0), s.get("sog", 0), s.get("name", ""), s.get("type", 0), mmsi, s.get("dest", ""), int(s["t"]), ship_kind(s.get("type")), next((h[1] for h in [ship_listed(mmsi, s.get("imo"))] if h and heavy(h[1])), "")]
    web = 0
    # if box and box[0] <= box[2] and conf("ships_web").lower() != "off":  # 화면 범위가 있을 때만: 수신소가 없는 바다(한국 근해 등)를 상업 추적 사이트의 자료로 채운다
    #     try:
    #         for r in web_ships(box, int(min(14, max(3, round(num(q.get("z"), 6)) + 1)))):
    #             if r[6] not in rows:
    #                 hit = ship_listed(r[6], None)
    #                 rows[r[6]] = r[:10] + [hit[1] if hit and heavy(hit[1]) else ""]
    #                 web += 1
    #     except Exception: pass
    found = [r for r in rows.values() if not box or inside(r[0], r[1], box)]
    if len(found) > 40000:
        found.sort(key=lambda r: -r[8]); found = found[:40000]
    return table(SHIP_COLS, found, total=len(rows), shown=len(found), stream=AIS["state"] if key else "열쇠 없음 (핀란드 근해만)", web=web, every=15 if len(found) <= 2000 else 30 if len(found) <= 8000 else 60)
