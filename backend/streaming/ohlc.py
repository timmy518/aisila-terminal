"""차트 봉 자료 해석."""


def candle_rows(r):
    q, stamps = ((r.get("indicators") or {}).get("quote") or [{}])[0] or {}, r.get("timestamp") or []
    rows = [[t, o, h, l, c, v or 0] for t, o, h, l, c, v in zip(stamps, q.get("open") or [], q.get("high") or [], q.get("low") or [], q.get("close") or [], q.get("volume") or [0] * len(stamps)) if None not in (o, h, l, c)]
    return rows
