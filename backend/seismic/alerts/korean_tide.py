"""한국 연안 조위 관측 알림."""
import time

import kr_tide
import tsunami_gate

def tide_items(now):
    """한국 해안 조위계 쓰나미 의심 (kr_tide.py). 공식 쓰나미 정보(한국 기상청 지진해일 발표가 먼저, 없으면 일본 기상청 예보 이상)가 나와 있으면 1곳만 넘어도"""
    try: official = bool(tsunami_gate.official())  # 조위계 근거(tsunami_gate)와 같은 판단 — 둘이 엇갈리지 않게
    except Exception: official = False
    over = kr_tide.suspect(official)
    if not over: return []
    hour = time.strftime("%Y%m%d%H", time.localtime(now))
    lat = sum(r["lat"] for r in over) / len(over); lon = sum(r["lon"] for r in over) / len(over)
    return [{"id": f"krtide:{hour}:{'3+' if len(over) >= 3 else len(over)}", "kind": "kr_tide", "level": 3, "region": "kr", "lat": lat, "lon": lon, "ts": int(now),
             "title": f"한국 해안 조위 이상 — 쓰나미 의심 {len(over)}곳" + (" (공식 쓰나미 정보 있음)" if official else ""),
             "body": " · ".join(f"{r['name']} {r['res']:+.0f}cm" for r in over) + " · 근거: " + (over[0].get("basis") or "공식 쓰나미 정보") + " · 국립해양조사원 1분 조위, 우리 계산(공식 아님) — 기상청 지진해일 특보 확인"}]
