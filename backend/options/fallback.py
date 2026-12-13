"""옵션 공급처 선택 순서."""
from markets.settings import settings
from options.providers.alpaca import _opt_alpaca
from options.providers.marketdata import _opt_marketdata
from options.providers.tradytics import _opt_tradytics

OPT_ORDER = ("marketdata", "alpaca", "tradytics")  # 기본 차례: 사용자가 고른 MarketData.app → 하루 한도 없는 Alpaca → 하루 50번뿐인 Tradytics (OCC 는 늘 마지막에 미결제약정만)
OPT_FETCH = {"marketdata": _opt_marketdata, "alpaca": _opt_alpaca, "tradytics": _opt_tradytics}


def _opt_order():
    """부를 차례 — settings.json 의 options_order(예: ["alpaca", "marketdata"])가 있으면 그것, 빠진 출처는 뒤에 붙인다"""
    want = settings().get("options_order")
    want = [s for s in want if s in OPT_FETCH] if isinstance(want, list) else []
    return list(dict.fromkeys(want + list(OPT_ORDER)))
