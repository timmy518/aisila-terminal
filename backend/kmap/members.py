"""국내 업종별 구성 종목과 규모 집계."""
import toss
from kmap.values import _num


def sector_members(want, progress):
    members, sizes = {}, {}
    for i, s in enumerate(want):
        sid = str(s["sectorId"])
        progress["progress"] = f"토스 섹터 {i + 1}/{len(want)}"
        stocks = (toss.get("/api/v1/sectors/" + sid + "/stocks", {"marketCountry": "KR"}) or {}).get("stocks") or []
        cap_sum = 0.0
        for st in stocks:
            sym = str(st.get("symbol") or "")
            if not sym: continue
            cap = _num(st.get("marketCapitalization"))
            m = members.setdefault(sym, {"name": st.get("name") or sym, "cap": cap, "d0": [], "d1": []})
            if cap and not m["cap"]: m["cap"] = cap
            m["d" + str(s["depth"])].append(sid)
            cap_sum += cap
        sizes[sid] = [len(stocks), cap_sum]
    return members, sizes
