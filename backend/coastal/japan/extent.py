"""일본 쓰나미 표지와 지도 표시 범위."""
from coastal.japan.areas import areas
from coastal.japan.codes import EAST_SEA, WARN


def apply_extent(st, best):
    A = areas()
    st["areas"] = sorted(best.values(), key=lambda a: (-a["lvl"], a["code"]))
    for a in st["areas"]: a["label"] = (A.get(a["code"]) or {}).get("label")
    st["level"] = max([a["lvl"] for a in st["areas"]] or [0])
    warn = [a for a in st["areas"] if a["kcode"] in WARN]
    st["key"] = "|".join(f"{a['code']}:{a['kcode']}" for a in sorted(warn, key=lambda a: a["code"]))  # 바뀌면(새 경보·높아짐) 화면이 자동 확대
    east = [a for a in warn if a["code"] in EAST_SEA]  # 한국 탭: 동해·대한해협 쪽 경보·주의보만
    st["east_key"] = "|".join(f"{a['code']}:{a['kcode']}" for a in sorted(east, key=lambda a: a["code"]))
    eb = [A[a["code"]]["bbox"] for a in east if a["code"] in A]
    st["east_bbox"] = [min(b[0] for b in eb), min(b[1] for b in eb), max(b[2] for b in eb), max(b[3] for b in eb)] if eb else None
    for a in st["areas"]: a["east"] = a["code"] in EAST_SEA
    bb = [A[a["code"]]["bbox"] for a in warn if a["code"] in A]
    if bb: st["bbox"] = [min(b[0] for b in bb), min(b[1] for b in bb), max(b[2] for b in bb), max(b[3] for b in bb)]
    for key in ("obs", "offshore"): st[key].sort(key=lambda o: -(o.get("h") or 0))
