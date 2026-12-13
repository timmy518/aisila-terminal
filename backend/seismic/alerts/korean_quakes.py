"""한국 기상청 지진 알림."""
from monitoring.kr_quakes import kma_quakes
from seismic.alerts.criteria import KR_LAND, KR_SEA, RECENT_S, RE_SEA

def kr_items(now):
    rows, _ = kma_quakes(); out = []
    for lon, lat, name, mag, inten, kind, rem, ts in rows:
        if ts is None or now - ts > RECENT_S or mag is None: continue
        if kind == "국내":
            sea = bool(RE_SEA.search(name or ""))
            if mag < (KR_SEA if sea else KR_LAND): continue
            lvl = 3 if mag >= 5.0 else 2
            out.append({"id": f"kr:{ts}:{name}", "kind": "kr", "level": lvl, "region": "kr", "lat": lat, "lon": lon, "ts": ts,
                        "title": f"한국 지진 규모 {mag:g}" + (" (바다)" if sea else ""), "body": f"{name}" + ((f" · {inten}" if "진도" in inten else f" · 진도 {inten}") if inten else "") + " · 기상청 발표"})
        elif inten:  # 국외 지진인데 국내 진도를 적어 낸 것
            out.append({"id": f"krx:{ts}:{name}", "kind": "kr_foreign", "level": 2, "region": "kr", "lat": lat, "lon": lon, "ts": ts,
                        "title": f"국외 지진 규모 {mag:g} — 국내 영향", "body": f"{name} · 국내 {inten} · 기상청 국외 지진 정보"})
    return out
