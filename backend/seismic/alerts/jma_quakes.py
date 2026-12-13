"""일본 기상청 관측 지진 알림."""
import jp_quake
from seismic.alerts.criteria import JP_SHINDO, RECENT_S


def append_quakes(out, now):
    try: jma = jp_quake.layer_jma({}).get("rows") or []
    except Exception: jma = []
    for lon, lat, mag, name, ts, depth, maxi, shindo, prefs, title, en in jma:
        if now - ts > RECENT_S or maxi not in JP_SHINDO: continue
        out.append({"id": f"jpq:{ts}:{name}", "kind": "jp_quake", "level": 3, "region": "jp", "lat": lat, "lon": lon, "ts": ts,
                    "title": f"일본 지진 최대 진도 {shindo} · M{mag:g}", "body": f"{name} · {prefs or ''} · 일본 기상청 발표"})
