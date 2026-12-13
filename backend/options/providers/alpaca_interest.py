"""알파카 계약별 미결제약정."""
from datetime import timedelta

from options.ny_time import _ny_now
from options.providers.alpaca_client import ALPACA_TRADE
from options.values import _i


def fetch_contracts(code, head, fetch):
    today = _ny_now().date()
    oi, token = {}, None
    for _ in range(50):  # 미결제약정은 계약 목록에만 있다 — 날짜를 안 주면 이번 주 만기만 오므로 앞뒤를 준다
        params = {"underlying_symbols": code, "status": "active", "expiration_date_gte": today.isoformat(), "expiration_date_lte": (today + timedelta(days=1500)).isoformat(), "limit": 10000}
        if token: params["page_token"] = token
        body = fetch(ALPACA_TRADE + "/v2/options/contracts", params, head)
        for c in body.get("option_contracts") or []:
            if isinstance(c, dict): oi[str(c.get("symbol") or "")] = (_i(c.get("open_interest")), str(c.get("open_interest_date") or ""))
        token = body.get("next_page_token")
        if not token: break
    return oi
