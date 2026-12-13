"""미국 배당 이력과 연간 배당액 대체."""
import yfinance as yf


def history_fallback(ticker, div, chart_price):
    if div == 0.0 and chart_price == 0.0:  # Yahoo 차트가 응답했는데 배당이 없으면 무배당 종목이다. 응답이 없었을 때만 yfinance로 다시 묻는다
        try:
            stock = yf.Ticker(ticker)
            hist = stock.history(period="1y")
            if not hist.empty and 'Dividends' in hist.columns:
                total_div = float(hist['Dividends'].sum())
                if total_div > 0: div = total_div
            if div == 0.0:
                div_rate = stock.info.get('dividendRate') or stock.info.get('trailingAnnualDividendRate')
                if div_rate: div = float(div_rate)
        except: pass
    return div
