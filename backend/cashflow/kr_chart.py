"""국내 종목의 차트 보완과 ETF 분배율 적용."""


def fill_chart_data(ticker_digits, price, div, etf_yield, query):
    chart_answered = False
    if price == 0.0 or div == 0.0:  # ETF처럼 네이버에 금액이 없으면 Yahoo 차트 API의 최근 1년 분배금 합계 (코스피 .KS, 없으면 코스닥 .KQ)
        for suffix in ['.KS', '.KQ']:
            chart_price, chart_div = query(f"{ticker_digits}{suffix}")
            if chart_price == 0.0: continue
            chart_answered = True
            if price == 0.0: price = chart_price
            if div == 0.0: div = chart_div
            break

    if div == 0.0 and etf_yield > 0: div = price * etf_yield / 100  # Yahoo에 분배금 내역이 없는 ETF는 네이버의 최근 1년 분배율로 환산
    return price, div, chart_answered
