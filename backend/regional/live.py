"""지역별 장중 캐시."""
import threading

from regional.intraday.overview import region_live
from regional.korea.live import kr_live
import time

from regional.assembly import LAST_CTX


LIVE = {"lock": threading.Lock()}
LIVE_FN = {"kr": kr_live, "jp": lambda ctx: region_live("jp", ctx), "cn": lambda ctx: region_live("cn", ctx), "eu": lambda ctx: region_live("eu", ctx)}


def live_data(name, load):
    with LIVE["lock"]:
        hit = LIVE.get(name)
        if hit and time.time() - hit[0] < ((3 if name == "kr" else 5) if hit[1]["open"] else 30): return hit[1]
        if name not in LAST_CTX: load(name)  # 60일 흐름·실현 변동성에 쓰는 일별 종가가 아직 없으면 한 번 만든다
        data = LIVE_FN[name](LAST_CTX.get(name) or {"px": {}})
        LIVE[name] = (time.time(), data)
        return data
