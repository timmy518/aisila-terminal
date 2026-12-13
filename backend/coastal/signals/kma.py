"""조위 연계 한국 기상청 지진 자료."""
from coastal.signals.distance import num


def collect_kma(quakes, errs):
    try:
        from monitoring.kr_quakes import kma_quakes
        rows, err = kma_quakes()  # [lon, lat, 이름, 규모, 진도, 국내/국외, 참고, 시각(초)]
        for r in rows or []:
            lat, lon, mag = num(r[1]), num(r[0]), num(r[3])
            if lat is None or lon is None or mag is None: continue
            quakes.append({"src": "기상청", "lat": lat, "lon": lon, "mag": mag, "depth": None, "ts": int(num(r[7]) or 0), "name": str(r[2] or "")})
        if err: errs.append("기상청 지진 목록: " + err)
    except Exception as e: errs.append("기상청 지진 목록: " + type(e).__name__)
