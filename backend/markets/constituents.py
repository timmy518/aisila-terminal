"""미국 지도 구성 종목."""
from bs4 import BeautifulSoup

from markets.cache import Cache
from markets.http import SESSION
from markets.tickers import ticker_key
from markets.workbook import _xlsx_rows

import re  # 게시본의 공식 보유 종목 기호 검증

SECTOR_KO = {"Information Technology": "기술", "Financials": "금융", "Communication Services": "커뮤니케이션",
             "Consumer Discretionary": "경기소비재", "Health Care": "헬스케어", "Industrials": "산업재",
             "Consumer Staples": "필수소비재", "Energy": "에너지", "Utilities": "유틸리티", "Materials": "소재",
             "Real Estate": "리츠·부동산"}
SPY_HOLDINGS = "https://www.ssga.com/us/en/intermediary/library-content/products/fund-data/etfs/us/holdings-daily-us-en-spy.xlsx"
# 게시용에서 웹 자동 수집 중지
# SP500_WIKI = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"


def load_constituents():
    """S&P 500 구성 종목. SPY 보유 내역의 종목과 비중을 쓴다."""

    res = SESSION.get(SPY_HOLDINGS, timeout=15)
    res.raise_for_status()
    rows = _xlsx_rows(res.content)
    head = next(i for i, r in enumerate(rows) if "Ticker" in r and "Weight" in r)
    # 게시용에서 웹 자동 수집 중지
    # ti, wi = rows[head].index("Ticker"), rows[head].index("Weight")
    # weights = {}
    # for r in rows[head + 1:]:
    #     try: weights[ticker_key(r[ti])] = float(r[wi])
    #     except (IndexError, ValueError): continue

    # res = SESSION.get(SP500_WIKI, timeout=15)
    # res.raise_for_status()
    # stocks = []
    # for tr in BeautifulSoup(res.text, "lxml").find("table", id="constituents").find_all("tr")[1:]:
    #     td = [c.get_text(strip=True) for c in tr.find_all("td")]
    #     if len(td) < 4 or td[2] not in SECTOR_KO: continue
    #     weight = weights.get(ticker_key(td[0]))
    #     if weight: stocks.append({"sym": td[0].replace(".", "-"), "name": td[1], "sector": SECTOR_KO[td[2]], "ind": td[3], "w": weight})
    # 공식 SPY 보유 내역의 정보만 사용한다. 세부 업종은 추정하지 않는다.
    columns = {title.strip(): i for i, title in enumerate(rows[head])}
    stocks = []
    for row in rows[head + 1:]:
        def field(name):
            i = columns.get(name)
            return row[i].strip() if i is not None and i < len(row) else ""
        symbol = field("Ticker").replace(".", "-").replace("/", "-")
        if not re.fullmatch(r"[A-Z]{1,6}(?:-[A-Z])?", symbol): continue
        sector = field("Sector")
        if symbol in ("USD", "CASH") or "cash" in sector.lower(): continue
        try: weight = float(field("Weight"))
        except ValueError: continue
        if weight > 0:
            stocks.append({"sym": symbol, "name": field("Name") or symbol,
                           "sector": SECTOR_KO.get(sector, sector or "미분류"),
                           "ind": "세부 업종 미제공", "w": weight})
    if len(stocks) < 400: raise RuntimeError(f"구성 종목 매칭 부족: {len(stocks)}개")
    return stocks


CONSTITUENTS = Cache("구성종목", load_constituents, 86400)
