"""국제 조위 지도 레이어."""
from coastal.description import how as describe
from coastal.ioc.snapshot import state

STATE_KO = {"normal": "평소", "high": "평소보다 큼", "over": "기준 넘음 — 쓰나미 의심 후보 (근거 있음)", "anom": "조위 이상 — 쓰나미 근거 없음 (풍랑·부진동 가능, 알림 안 냄)", "nobase": "기준 재는 중", "nodata": "자료 없음",
            "late": "자료 늦음 (30분 넘게 새 값 없음 — 세지 않음)", "gap": "최근 자료에 빈칸 (이번엔 재지 않음)"}


def layer(q):
    """레이어 '동아시아 해안 조위 (IOC)' — 관측소마다 15분 어긋남(cm) 표지"""
    st = state()
    if st.get("need"): return {"cols": [], "rows": [], "need": "ioc_slsmf_key"}
    cols = ["lon", "lat", "b", "state", "name", "country", "en", "code", "tide", "res", "peak", "lim", "run", "ts", "how"]
    rows = []
    for r in st["rows"]:
        b = "–" if r["res"] is None else f"{r['res']:+.0f}"
        how = describe(r, STATE_KO)
        rows.append([r["lon"], r["lat"], b, r["state"], r["name"], r["country"], r["en"], r["code"], r["tide"], r["res"], r["peak"], r["lim"], r["run"], r["ts"], how])
    out = {"cols": cols, "rows": rows, "every": 60}
    if st["error"]: out["error"] = st["error"]
    elif not rows: out["note"] = "처음 받는 중 (기준을 처음 재면 2~3분)"
    return out


LAYERS = {"ioc_tide": layer}
