"""동아시아 조위 관측 알림."""
import time

import ioc_tide
import tsunami_gate

def ioc_items(now):
    """동아시아 해안 조위계 쓰나미 의심 (ioc_tide.py — IOC 해수면 감시). 규칙은 한국 조위와 같다. 한국 관측소만 넘었으면 대한민국 탭, 아니면 일본 탭으로"""
    try: official = bool(tsunami_gate.official())  # 한국 조위와 같은 판단 (한국 기상청 발표가 먼저, 없으면 일본 기상청)
    except Exception: official = False
    over = ioc_tide.suspect(official)
    if not over: return []
    hour = time.strftime("%Y%m%d%H", time.localtime(now))
    lat = sum(r["lat"] for r in over) / len(over); lon = sum(r["lon"] for r in over) / len(over)
    region = "kr" if all(r["country"] == "한국" for r in over) else "jp"
    names = " · ".join(r["country"] + " " + r["name"] + " " + format(r["res"], "+.0f") + "cm" for r in over[:6]) + (" …" if len(over) > 6 else "")
    return [{"id": "ioctide:" + hour + ":" + ("3+" if len(over) >= 3 else str(len(over))), "kind": "ioc_tide", "level": 3, "region": region, "lat": lat, "lon": lon, "ts": int(now),
             "title": "동아시아 해안 조위 이상 — 쓰나미 의심 " + str(len(over)) + "곳" + (" (공식 쓰나미 정보 있음)" if official else ""),
             "body": names + " · 근거: " + (over[0].get("basis") or "공식 쓰나미 정보") + " · IOC 해수면 감시 1분 자료, 우리 계산(공식 아님) — 일본 기상청·한국 기상청 발표 확인"}]
