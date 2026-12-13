"""일본 쓰나미 발표와 후속 관측 연결."""
from coastal.japan.detail import detail
from coastal.japan.estimated import estimated
from coastal.japan.observed import observed


def add_observations(st, last, eid):
    for k2, key in (("VTSE51", "obs"), ("VTSE52", "offshore")):  # 같은 지진의 관측
        y = last.get((eid, k2))
        if not y or y.get("ift") == "取消": continue
        try: st[key] += observed(detail(y["json"]), eid)
        except Exception: pass
        if k2 == "VTSE52":
            try: st["estimate"] += estimated(detail(y["json"]), eid)
            except Exception: pass
