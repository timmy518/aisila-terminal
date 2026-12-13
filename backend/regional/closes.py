"""지역별 종가 시계열."""

def closes(symbols, rng="1y"):
    """Yahoo 일별 종가: {종목: [(시각, 종가)…]}"""
    from markets.spark import yahoo_spark
    raw = yahoo_spark(list(dict.fromkeys(symbols)), rng, "1d")
    return {s: [(t, c) for t, c in zip((raw.get(s) or {}).get("timestamp") or [], (raw.get(s) or {}).get("close") or []) if c is not None] for s in symbols}
