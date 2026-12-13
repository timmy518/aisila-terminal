"""기상청 지진해일 상태 응답 구성."""
import time

from weather_kr.tsunami.current import current
from weather_kr.tsunami.levels import TSU_KO
from weather_kr.tsunami.map_bounds import TSU_COAST
from weather_kr.tsunami.matching import match_bulletin
from weather_kr.tsunami.points import display_points
from weather_kr.tsunami.policy import TSU_EVERY, TSU_WINDOW_S
from weather_kr.tsunami.state import TSU
from weather_kr.tsunami.times import tsu_when

def tsu_view(need=""):
    """지금 상태 → dict (레이어·알림 띠·지진 알림·조위계 근거가 같이 쓴다). rec 은 보이는 발표 — 마지막 발표(오래된 것이어도)이거나, 발효 중인 경보·주의보를
    붙잡아 둔 동안에는 그 특보. later 는 붙잡아 둔 특보 뒤에 올라온 정보. 나머지는 '지금 발표'일 때만 찬다"""
    now = time.time()
    r, later, cur, lvl = current(need, now)
    areas, msg = match_bulletin(r, cur)
    pts, coast = display_points(areas, r, cur, lvl)
    label = (r.get("msg") or TSU_KO[lvl]) if cur else ""
    when = tsu_when(r["issued"], now) if r else ""
    bbox = [round(min(p[0] for p in pts) - 0.4, 3), round(min(p[1] for p in pts) - 0.4, 3), round(max(p[0] for p in pts) + 0.4, 3), round(max(p[1] for p in pts) + 0.4, 3)] if pts else None
    return {"need": need, "loading": TSU["recs"] is None and not TSU["error"] and not need, "error": "" if need else TSU["error"], "at": int(TSU["at"]), "ok_at": int(TSU["ok_at"]),
            "now": int(now), "every": TSU_EVERY, "window_h": TSU_WINDOW_S // 3600, "current": cur, "level": lvl, "kind": TSU_KO.get(lvl, ""), "label": label,
            "issued": r["issued"] if r else 0, "when": when, "official": ("한국 기상청 " + label + " · " + when + " 발표") if cur and lvl >= 1 else "",
            "key": (str(r["issued"]) + ":" + str(lvl)) if cur else "", "rec": dict(r) if r else None, "areas": areas, "bbox": bbox,
            "center": [round((TSU_COAST[0] + TSU_COAST[2]) / 2, 3), round((TSU_COAST[1] + TSU_COAST[3]) / 2, 3)] if coast
            else [round(sum(p[0] for p in pts) / len(pts), 3), round(sum(p[1] for p in pts) / len(pts), 3)] if pts else None,
            "msg": msg, "msg_error": TSU["msg_error"] if cur else "", "said": "" if need else TSU["said"],
            "later": {"msg": later.get("msg") or TSU_KO[1], "issued": later["issued"], "when": tsu_when(later["issued"], now)} if later else None}
