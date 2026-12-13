"""일본 기상청 지진 발표와 관제 레이어."""
import re
import time
from datetime import datetime

import requests

PREF_KO = ["", "홋카이도", "아오모리", "이와테", "미야기", "아키타", "야마가타", "후쿠시마", "이바라키", "도치기", "군마", "사이타마", "지바", "도쿄", "가나가와", "니가타", "도야마",
           "이시카와", "후쿠이", "야마나시", "나가노", "기후", "시즈오카", "아이치", "미에", "시가", "교토", "오사카", "효고", "나라", "와카야마", "돗토리", "시마네",
           "오카야마", "히로시마", "야마구치", "도쿠시마", "가가와", "에히메", "고치", "후쿠오카", "사가", "나가사키", "구마모토", "오이타", "미야자키", "가고시마", "오키나와"]

JMA_LIST = "https://www.jma.go.jp/bosai/quake/data/list.json"
JMA = {"at": 0.0, "rows": None, "error": ""}
SHINDO_KO = {"1": "1", "2": "2", "3": "3", "4": "4", "5-": "5약", "5+": "5강", "6-": "6약", "6+": "6강", "7": "7"}


def where(cod):  # '+32.4+130.6-10000/' → (위도, 경도, 깊이 km)
    m = re.match(r"^([+-][\d.]+)([+-][\d.]+)(?:([+-]\d+))?/", cod or "")
    return (float(m.group(1)), float(m.group(2)), abs(int(m.group(3))) / 1000 if m.group(3) else None) if m else None


def layer_jma(q):
    """레이어 '기상청 지진 정보' — 기상청 지진 목록(1분 보관)을 지진마다 하나로: 진원은 진원이 있는 마지막 발표, 진도는 진도가 있는 마지막 발표. 7일 안, 진원이 있는 것"""
    cols = ["lon", "lat", "mag", "name", "ts", "depth", "maxi", "shindo", "prefs", "title", "en"]
    if JMA["rows"] is None or time.time() - JMA["at"] > 60:
        try:
            lst = requests.get(JMA_LIST, timeout=10, headers={"User-Agent": "Mozilla/5.0 (AISiLa Terminal; personal viewer)"}).json()
            by = {}
            for x in sorted(lst if isinstance(lst, list) else [], key=lambda x: str(x.get("rdt") or "")):
                if not x.get("eid") or x.get("ift") == "取消": continue
                qd = by.setdefault(x["eid"], {})
                at = where(x.get("cod"))
                if at: qd.update(lat=at[0], lon=at[1], depth=at[2], anm=x.get("anm") or "", en=x.get("en_anm") or "", mag=x.get("mag") or "")
                if x.get("maxi"): qd["maxi"] = x["maxi"]
                if isinstance(x.get("int"), list) and x["int"]: qd["int"] = x["int"]
                qd.setdefault("at", x.get("at")); qd["ttl"] = x.get("ttl") or ""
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
            JMA.update(at=time.time(), rows=rows, error="")
        except Exception as e:
            JMA.update(at=time.time() - 30, error=f"기상청 지진 목록을 받지 못했습니다 ({type(e).__name__})")  # 30초 뒤 다시
            if JMA["rows"] is None: return {"cols": cols, "rows": [], "every": 30, "error": JMA["error"]}
    return {"cols": cols, "rows": JMA["rows"], "every": 60}
