"""랩 시계열 정렬과 주기."""

def series(key, name, days, values, unit="", extra=None):
    """소스 함수들이 돌려주는 공통 모양. t: 날짜 수(오름차순), v: 값(봉 자료면 종가). extra에 o·h·l·vol을 넣으면 봉으로 그릴 수 있다."""
    rows = sorted((d, i) for i, d in enumerate(days))
    order = [i for _, i in rows]
    t = [d for d, _ in rows]
    gaps = sorted(b - a for a, b in zip(t, t[1:]))
    gap = gaps[len(gaps) // 2] if gaps else 1
    out = {"key": key, "name": name or key, "unit": unit or "", "freq": "D" if gap <= 4 else "W" if gap <= 9 else "M" if gap <= 35 else "Q" if gap <= 100 else "A",
           "t": t, "v": [values[i] for i in order]}
    for field, column in (extra or {}).items(): out[field] = [column[i] for i in order]
    return out
