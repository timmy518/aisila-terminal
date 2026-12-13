"""배당·분할 대상 종목."""
from markets.constituents import CONSTITUENTS
from markets.tickers import ticker_key

# 배당락·분할을 챙길 ETF. 개별 종목은 S&P 500 구성 종목만 본다
WATCH_ETFS = {"SCHD", "JEPI", "JEPQ", "VYM", "VIG", "DGRO", "DVY", "HDV", "SPYD", "NOBL", "SPY", "VOO", "IVV", "VTI", "QQQ", "QQQM",
              "DIA", "IWM", "TLT", "IEF", "BND", "AGG", "LQD", "HYG", "SOXX", "SMH", "XLK", "XLF", "XLE", "XLV"}


def _div_watched():
    """배당락·분할을 챙길 종목: S&P 500 구성 종목과 주요 ETF. 반환: {맞춤 키: 표시 이름}
    (10-28 이름 바꿈: 예전엔 _watched 였는데 아래 시세 쪽 _watched(목록)가 같은 이름으로 덮어써서, 배당·분할 일정이 목록을 사전처럼 쓰다 비거나 오류가 났다)"""
    names = {ticker_key(s["sym"]): s["name"] for s in (CONSTITUENTS.get() or [])}
    names.update({etf: "" for etf in WATCH_ETFS if etf not in names})
    return names
