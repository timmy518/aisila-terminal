"""일본 기상청 쓰나미 알림."""
import jp_tsunami


def append_tsunami(out, now):
    try: st = jp_tsunami.tsunami_state()
    except Exception: st = None
    if st and st.get("level", 0) >= 2:
        warn = [a for a in st["areas"] if a["lvl"] >= 2]; top = warn[0]
        east = [a for a in warn if a["code"] in jp_tsunami.EAST_SEA]
        b = st.get("bbox") or [None] * 4
        out.append({"id": f"tsu:{st['key']}", "kind": "jp_tsunami", "level": 4 if top["lvl"] >= 3 else 3, "region": "kr" if east else "jp",
                    "lat": (b[1] + b[3]) / 2 if b[0] is not None else None, "lon": (b[0] + b[2]) / 2 if b[0] is not None else None, "ts": int(now),
                    "title": f"일본 {top['kind']} · {len(warn)}구역" + (" · 동해 쪽 포함" if east else ""),
                    "body": " · ".join(f"{a['name']} {a['height']}" for a in warn[:5]) + (" … " if len(warn) > 5 else "") + " · 일본 기상청 발표"})
