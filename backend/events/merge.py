"""달력 보조 자료 중복 제거."""
from markets.tickers import ticker_key

def _with_extra(rows, extra):
    """나스닥 줄에 Massive 줄을 보탠다 — 같은 날·같은 종목이 나스닥에 있으면 나스닥 줄을 그대로 두고 Massive 줄은 버린다. 날짜 순(같은 날은 나스닥 줄 먼저)."""
    have = {(r["date"], ticker_key(r["sym"])) for r in rows}
    return sorted(rows + [r for r in extra if (r["date"], ticker_key(r["sym"])) not in have], key=lambda r: r["date"])
