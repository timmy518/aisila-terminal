"""항공 지도 레이어."""
import math
import time
from concurrent.futures import ThreadPoolExecutor

from monitoring.aviation.auth import _token
from monitoring.aviation.overview import AC_COLS, live_world
from monitoring.aviation.pacing import _pace
from monitoring.aviation.rows import _ac_rows, _circle
from monitoring.aviation.source import _opensky
from monitoring.bounds import bbox
from monitoring.cache import cached
from monitoring.http import fetch
from monitoring.records import num, table

def live_flights(q):
    """화면 범위의 항공기. 반경 250해리 원 몇 개로 덮이는 범위는 원으로(10~20초), 그보다 넓으면 OpenSky로 답한다.
    OpenSky 열쇠가 있으면 넓은 화면도 그 범위만 10초 안팎으로 받고, 없으면 원 12개를 넘는 화면은 전 세계 한 장(15분)이 된다."""
    box, token = bbox(q), _token()
    if not box: box = [num(q.get("lon"), 127.0) - 4, num(q.get("lat"), 37.5) - 3, num(q.get("lon"), 127.0) + 4, num(q.get("lat"), 37.5) + 3]
    mid_lat, mid_lon = (box[1] + box[3]) / 2, (box[0] + box[2]) / 2
    wide, tall = (box[2] - box[0]) * 60 * max(0.2, math.cos(math.radians(mid_lat))), (box[3] - box[1]) * 60  # 가로·세로 (해리)
    nx, ny = max(1, math.ceil(wide / 470)), max(1, math.ceil(tall / 470))  # 반경 250해리 원을 가로 nx개, 세로 ny개
    limit = 30 if token else 12
    if box[0] > box[2] or nx * ny > limit: return live_world(q)
    if nx * ny > 6 and token:
        big, ttl = [math.floor(box[0]), math.floor(box[1]), math.ceil(box[2]), math.ceil(box[3])], _pace(10, token)
        def make():
            rows, ts = _opensky(big)
            return table(AC_COLS, rows, source="OpenSky", ts=ts, every=ttl)
        try: return {**cached("skybox:" + ",".join(map(str, big)), ttl, make), "limit": limit}
        except Exception: pass  # 안 되면 아래의 원으로
        if nx * ny > 12: return live_world(q)
    if nx * ny == 1: spots = [(mid_lat, mid_lon, int(min(250, max(40, math.hypot(wide, tall) / 2))))]
    else: spots = [(box[1] + (box[3] - box[1]) * (j + 0.5) / ny, box[0] + (box[2] - box[0]) * (i + 0.5) / nx, 250) for j in range(ny) for i in range(nx)]
    def one(arg):
        try: return _circle(arg[1][0], arg[1][1], arg[1][2], flip=arg[0] % 2 == 1)
        except Exception as e: return "", str(e)[:60]
    with ThreadPoolExecutor(max_workers=4) as pool: got = list(pool.map(one, enumerate(spots)))
    planes, source = {}, ""
    for name, rows in got:
        if isinstance(rows, str): continue
        source = source or name
        for row in rows: planes[row[6]] = row
    if not planes and all(isinstance(rows, str) for _, rows in got): raise RuntimeError(got[0][1])
    return table(AC_COLS, list(planes.values()), source=source, ts=int(time.time()), every=10 if len(spots) <= 2 else 15 if len(spots) <= 6 else 20, limit=limit)


def live_mil(q):
    """위치를 내보내는 군용기 (전 세계). 두 수신망(adsb.lol, adsb.fi)의 군용 목록을 합치고, OpenSky 전 세계 한 장에서 군용 번호 대역인 것을 보탠다.
    군용기 대부분은 위치를 내보내지 않으므로 전 세계를 합쳐도 수백 대다."""
    def make():
        planes, notes = {}, []
        for name, url in (("adsb.lol", "https://api.adsb.lol/v2/mil"), ("adsb.fi", "https://opendata.adsb.fi/api/v2/mil")):
            try:
                body = fetch(url, timeout=20).json()
                rows = _ac_rows(body.get("ac") or body.get("aircraft") or [])
                for r in rows:
                    r[9] = 1; planes.setdefault(r[6], r)
                notes.append(f"{name} {len(rows)}")
            except Exception: pass
        try:
            world, more = cached("world_for_mil", 60, lambda: live_world(q)), 0
            for r in world["rows"]:
                if r[9] and r[6] not in planes:
                    planes[r[6]] = r; more += 1
            notes.append(f"OpenSky +{more}")
        except Exception: pass
        if not planes: raise RuntimeError("군용기 목록을 받지 못함")
        return table(AC_COLS, list(planes.values()), source=" · ".join(notes), ts=int(time.time()))
    return cached("mil", 20, make)
