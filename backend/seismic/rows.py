"""일본 기상청 지진 관측 행 구성."""
import re
import time
from datetime import datetime

from seismic.labels import PREF_KO, SHINDO_KO


def report_rows(by):
    rows, cut = [], time.time() - 7 * 86400
    rank = ["1", "2", "3", "4", "5-", "5+", "6-", "6+", "7"]
    for eid, qd in by.items():
        if qd.get("lat") is None: continue
        try: ts = int(datetime.fromisoformat(qd["at"]).timestamp())
        except (TypeError, ValueError): continue
        if ts < cut: continue
        prefs = sorted(qd.get("int") or [], key=lambda p: -rank.index(p.get("maxi")) if p.get("maxi") in rank else 0)
        text = " · ".join(f"{PREF_KO[int(p['code'])] if str(p.get('code', '')).isdigit() and int(p['code']) < len(PREF_KO) else p.get('code')} {SHINDO_KO.get(p.get('maxi'), p.get('maxi') or '')}" for p in prefs[:12])
        mx = qd.get("maxi") or ""
        rows.append([round(qd["lon"], 3), round(qd["lat"], 3), float(qd["mag"]) if re.match(r"^[\d.]+$", str(qd.get("mag") or "")) else 0, qd.get("anm") or "진원 조사 중", ts,
                     round(qd["depth"]) if qd.get("depth") is not None else None, mx, SHINDO_KO.get(mx, mx or "–"), text, qd.get("ttl") or "", qd.get("en") or ""])
    rows.sort(key=lambda r: r[4])  # 새것이 위에 그려지게
    return rows
