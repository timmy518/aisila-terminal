"""알파카 호가 페이지 조회."""
from urllib.parse import quote

from options.providers.alpaca_client import ALPACA_DATA
from options.values import OptSkip


def fetch_snapshots(code, head, fetch):
    snaps, token = {}, None
    for _ in range(200):  # 한 번에 1,000계약 — 큰 체인(SPY 1만여 계약)도 수십 번이면 끝난다
        params = {"feed": "indicative", "limit": 1000}
        if token: params["page_token"] = token
        body = fetch(ALPACA_DATA + "/v1beta1/options/snapshots/" + quote(code), params, head)
        snaps.update(body.get("snapshots") or {})
        token = body.get("next_page_token")
        if not token: break
    if not snaps: raise OptSkip("그 종목 옵션 없음")
    return snaps
