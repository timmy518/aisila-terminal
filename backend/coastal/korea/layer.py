"""국내 조위 지도 레이어."""
from coastal.description import how
from coastal.korea.snapshot import state

def layer(q):
    """레이어 '한국 해안 조위 (국립해양조사원)' — 관측소마다 15분 어긋남(cm) 표지"""
    st = state()
    cols = ["lon", "lat", "b", "state", "name", "code", "tide", "res", "peak", "lim", "run", "ts", "how"]
    rows = []
    for r in st["rows"]:
        b = "–" if r["res"] is None else f"{r['res']:+.0f}"
        rows.append([r["lon"], r["lat"], b, r["state"], r["name"], r["code"], r["tide"], r["res"], r.get("peak"), r["lim"], r["run"], r["ts"],
                     how(r)])
    out = {"cols": cols, "rows": rows, "every": 60}
    if st["error"]: out["error"] = st["error"]
    elif not rows: out["note"] = "처음 받는 중 (1~2분)"
    return out


LAYERS = {"kr_tide": layer}
