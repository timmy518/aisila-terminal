"""미국 가격 마지막 대체 조회."""
import yfinance as yf


def fill_last_price(ticker, price):
    if price == 0.0:
        try: price = float(yf.Ticker(ticker).fast_info.get('lastPrice', 0.0))
        except: pass
    return price
