"""기상청 지진해일 지도 레이어."""
from weather_kr.tables import table
from weather_kr.tsunami.levels import TSU_KO
from weather_kr.tsunami.policy import TSU_EVERY
from weather_kr.tsunami.service import tsunami_state
from weather_kr.tsunami.times import tsu_when

TSU_COLS = ["lon", "lat", "name", "b", "kind", "what", "area", "msg", "loc", "mag", "eq", "ts", "text", "state"]


def live_tsunami(q):
    """레이어 '지진해일 특보·정보 (한국 기상청)' — 지금 발표의 해안 구역 표지(대략 자리). 해안 구역을 못 찾은 발표는 진앙에. 지금 발표가 없으면 빈 표 (예외를 내지 않는다)"""
    st = tsunami_state()
    if st["need"]: return table(TSU_COLS, [], need=st["need"])
    rows, r, m = [], st["rec"] or {}, st["msg"] or {}
    if st["current"]:
        text = " · ".join(x for x in (m.get("ann") or "", ("당부: " + m["rem"]) if m.get("rem") else "") if x)
        state = st["when"] + " 발표 · " + ("국내 지진" if r.get("local") else "국외 지진") + ((" · 그 뒤 " + st["later"]["when"] + " " + st["later"]["msg"]) if st.get("later") else "") + ((" · 통보문을 못 받음: " + st["msg_error"]) if st["msg_error"] else "") + ((" · 마지막 받기 실패: " + st["error"]) if st["error"] else "")
        tail = [st["label"], r.get("loc") or "", r.get("mag"), r.get("eq") or None, st["issued"], text, state]
        for a in st["areas"]:
            rows.append([a["lon"], a["lat"], TSU_KO[a["lvl"]] + " · " + a["zone"], "해제" if a["lvl"] == 0 else a["what"], TSU_KO[a["lvl"]], a["what"], r.get(a["cat"]) or ""] + tail)
        if not st["areas"] and r.get("lon") is not None and r.get("lat") is not None:
            said = " / ".join(x for x in (r.get("warn"), r.get("adv"), r.get("warn_off"), r.get("adv_off")) if x)
            rows.append([r["lon"], r["lat"], st["label"] + " · " + (r.get("loc") or "진앙"), "정보" if st["level"] == 1 else "진앙", st["kind"], "진앙",
                         "발표에 찍을 수 있는 해안 구역이 없어 진앙에 찍음" + ((" — 기상청 글: " + said) if said else "")] + tail)
    note = "" if rows else "지금 발표 중인 기상청 지진해일 특보·정보가 없습니다" + ((" (마지막 발표 " + tsu_when(st["issued"]) + " " + (r.get("msg") or "") + ")") if r else "")
    return table(TSU_COLS, rows, every=TSU_EVERY, loading=st["loading"] or None, error=st["error"] or None, note=note)
