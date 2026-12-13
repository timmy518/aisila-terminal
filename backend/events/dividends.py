"""Massive 배당 내역 정리."""
from events.dates import _iso_day
from events.massive import _massive
from markets.tickers import ticker_key

def _massive_divs(first, last, watched):
    """기간 안 배당락 → 달력 줄 [{date, sym, name, rate, pay}] (나스닥 _div_day 와 같은 꼴). 챙기는 종목·달러만.
    같은 날·같은 종목이 둘이면(정기+특별처럼) 한 줄로 — 금액은 더하고 지급일은 앞의 것.
    응답이 통째로 비면 실패로 본다 — 이 기간 미국 전체 배당락은 수천 줄이라 0줄은 출처 쪽 이상이고, 성공으로 두면 전에 받은 줄이 12시간 동안 지워진다."""
    rows, raw = {}, _massive("/stocks/v1/dividends", {"ex_dividend_date.gte": first.isoformat(), "ex_dividend_date.lte": last.isoformat(), "limit": 5000})
    if not raw: raise RuntimeError("빈 응답 (이 기간 미국 전체 배당락 0줄)")
    for it in raw:
        key, day = ticker_key(it.get("ticker") or ""), _iso_day(it.get("ex_dividend_date"))
        if key not in watched or not day or (it.get("currency") or "USD") != "USD": continue
        try: cash = float(it["cash_amount"])
        except (KeyError, TypeError, ValueError): continue
        pay, row = _iso_day(it.get("pay_date")), rows.get((day, key))
        if row: row.update(rate=round(row["rate"] + cash, 6), pay=row["pay"] or pay)
        else: rows[(day, key)] = {"date": day, "sym": it["ticker"], "name": watched[key], "rate": cash, "pay": pay}
    return sorted(rows.values(), key=lambda r: (r["date"], r["sym"]))
