"""국내 배당 이력 보완."""
from cashflow.distributions import positive_total
import yfinance as yf


def history_fallback(ticker_digits, div, chart_answered):
    if div == 0.0 and not chart_answered:
        for suffix in ['.KS', '.KQ']:
            try:
                hist = yf.Ticker(f"{ticker_digits}{suffix}").history(period="1y")
                div = positive_total(hist)
                if div:
                    break
            except: continue
    return div
