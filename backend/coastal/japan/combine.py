"""일본 쓰나미 발표 취합."""
import time

from coastal.japan.active import active_areas
from coastal.japan.detail import detail
from coastal.japan.events import add_event
from coastal.japan.supplements import add_observations
from coastal.japan.values import epoch


def combine(st, last):
    now, best = time.time(), {}
    for (eid, k), x in last.items():
        if k != "VTSE41" or x.get("ift") == "取消": continue
        rdt = epoch(x.get("rdt"))
        if rdt is None or now - rdt > 48 * 3600: continue
        try: d = detail(x["json"])
        except Exception as e:
            st["error"] = f"쓰나미 발표 상세를 받지 못했습니다 ({type(e).__name__})"; continue
        valid = epoch((d.get("Head") or {}).get("ValidDateTime"))
        if valid and valid < now: continue  # 예보는 유효 시각이 지나면 끝
        body = d.get("Body") or {}
        alive = active_areas(body, eid)
        if not alive: continue
        add_event(st, d, x, body, alive, eid, rdt, valid)
        for a in alive:
            if a["code"] not in best or a["lvl"] > best[a["code"]]["lvl"]: best[a["code"]] = a
        add_observations(st, last, eid)
    return best
