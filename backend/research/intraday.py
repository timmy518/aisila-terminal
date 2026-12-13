"""장중 거래량 누계."""
from datetime import datetime, timezone
from urllib.parse import quote

from markets.http import SESSION
from markets.instruments import RE_KR_TICKER
from markets.refresh import map_ttl

live_ttl = lambda: 60 if map_ttl() == 120 else 900  # 장중에는 1분, 장이 닫혀 있으면 15분


def load_stock_intraday(sym):
    """오늘(가장 최근 거래일)의 5분 단위 누적 거래량을 지난 20거래일 같은 시각 평균과 견준다."""
    res = SESSION.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{quote(sym)}", params={"range": "1mo", "interval": "5m", "includePrePost": "false"}, timeout=20)
    res.raise_for_status()
    r = res.json()["chart"]["result"][0]
    offset, q = r["meta"]["gmtoffset"], r["indicators"]["quote"][0]
    opening = 540 if RE_KR_TICKER.fullmatch(sym) else 570
    days = {}  # 날짜(현지) -> {장 시작 뒤 몇 번째 5분: (거래량, 종가)}
    for t, vol, close in zip(r["timestamp"], q["volume"], q["close"]):
        local = t + offset
        slot = (local % 86400 - opening * 60) // 300
        if 0 <= slot < 78: days.setdefault(local // 86400, {})[slot] = (vol or 0, close)
    order = sorted(days)
    if len(order) < 2: raise RuntimeError("장중 자료 부족")
    today, past = days[order[-1]], [days[d] for d in order[-21:-1]]
    last = max(today)

    def cumulative(day, upto=77):
        total, out = 0, []
        for slot in range(78):
            total += day.get(slot, (0, None))[0]
            out.append(total if slot <= upto else None)
        return out
    past_cum = [cumulative(d) for d in past]
    avg = [sum(c[slot] for c in past_cum) / len(past_cum) for slot in range(78)]
    mine = cumulative(today, last)
    price = [today[slot][1] if slot in today else None for slot in range(78)]
    return {"date": datetime.fromtimestamp(order[-1] * 86400, timezone.utc).date().isoformat(), "days": len(past), "last": last,
            "opening": opening, "today": mine, "avg": [round(v) for v in avg], "price": price, "prev": r["meta"].get("chartPreviousClose")}
