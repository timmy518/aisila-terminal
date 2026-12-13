"""한국 지진해일 알림."""
import kma
from seismic.alerts.criteria import RECENT_S

def kr_tsunami_items(now):
    """한국 기상청 지진해일 특보·정보 (kma.tsunami_state — 60초 보관). 경보·주의보는 발효 중인 동안 늘 목록에 둔다(시각 = 지금, 발표가 바뀌면 새 알림
    — 터미널을 늦게 열어도 뜬다, 일본 쓰나미 알림과 같은 방식). 정보는 발표 뒤 30분 안만. 해제는 알리지 않는다(지도 레이어·알림 띠에만)"""
    st = kma.tsunami_state()
    lvl = st.get("level", -1)
    if not st.get("current") or lvl < 1 or (lvl == 1 and now - (st.get("issued") or 0) > RECENT_S): return []
    r, m = st.get("rec") or {}, st.get("msg") or {}
    where = " · ".join(x for x in (("경보 " + r["warn"]) if r.get("warn") else "", ("주의보 " + r["adv"]) if r.get("adv") else "") if x)
    eq = (r.get("loc") or "") + ((" 규모 " + format(r["mag"], "g")) if r.get("mag") is not None else "")
    ann = m.get("ann") or ""
    body = " · ".join(x for x in (where, eq, ann[:160] + ("…" if len(ann) > 160 else ""), "한국 기상청 " + (st.get("when") or "") + " 발표") if x)
    c = st.get("center") or [None, None]
    return [{"id": "krtsu:" + str(st.get("issued")) + ":" + str(lvl), "kind": "kr_tsunami", "level": 4 if lvl >= 3 else 3 if lvl == 2 else 2, "region": "kr",
             "lat": c[1], "lon": c[0], "ts": int(now) if lvl >= 2 else int(st.get("issued") or now), "title": "한국 기상청 " + (st.get("label") or st.get("kind") or "지진해일 발표"), "body": body}]
