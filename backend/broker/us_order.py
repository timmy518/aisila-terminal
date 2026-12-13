"""토스 미국 시세 우선순위."""

def us_priority(syms):
    """웹소켓에 먼저 붙일 순서: 차트·시장 목록(지도·테이프 밖) > 테이프 40 > 지도 큰 칸(비중 순)"""
    from markets.heatmap import MAP
    from markets.tape_symbols import TAPE_STOCKS
    try: weight = {r["sym"]: float(r.get("w") or 0) for r in (MAP.data or [])}
    except Exception: weight = {}
    tape = set(TAPE_STOCKS)
    return sorted(syms, key=lambda s: (1 if s in tape else 2 if s in weight else 0, -weight.get(s, 0), s))
