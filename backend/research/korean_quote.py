"""국내 종목 시세와 전일 종가."""
from research.values import _num, _raw


def korean_quote(price, basic, state):
    price = dict(price)
    px, diff = _num(basic.get("closePrice")), _num(basic.get("compareToPreviousClosePrice"))
    if px is not None:
        price.update(regularMarketPrice=px, regularMarketChange=diff,
                     regularMarketPreviousClose=px - diff if diff is not None else None,
                     regularMarketChangePercent=None)
        percent = _num(basic.get("fluctuationsRatio"))
        if percent is not None: price["regularMarketChangePercent"] = percent / 100
        state = {"OPEN": "REGULAR", "CLOSE": "CLOSED"}.get(basic.get("marketStatus"), state)
    if _raw(price, "regularMarketPrice") is None:
        raise ValueError("국내 시세를 받지 못했습니다")
    price.update(exchangeName=basic.get("stockExchangeName"), currency="KRW")
    return price, state
