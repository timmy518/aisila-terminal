"""국내 배당 이력 보완."""
import yfinance as yf


def history_fallback(ticker_digits, div, chart_answered):
    if div == 0.0 and not chart_answered:
        for suffix in ['.KS', '.KQ']:
            try:
                hist = yf.Ticker(f"{ticker_digits}{suffix}").history(period="1y")
                if not hist.empty and 'Dividends' in hist.columns:
                    total_div = float(hist['Dividends'].sum())
                    if total_div > 0: 
                        div = total_div
                        break
            except: continue
    return div
