"""현금흐름 네이버 현재가."""


def naver_price(session, ticker_digits):
    try:
        url = f"https://polling.finance.naver.com/api/realtime/domestic/stock/{ticker_digits}"
        res = session.get(url, timeout=5).json()
        return float(res['datas'][0]['closePrice'].replace(',', ''))
    except Exception:
        return 0.0
