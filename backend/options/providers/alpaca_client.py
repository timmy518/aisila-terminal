"""알파카 옵션 요청과 상태 처리."""
import time

from markets.http import SESSION
from options.quota import OPT_SRC
from options.values import OptSkip

ALPACA_DATA, ALPACA_TRADE = "https://data.alpaca.markets", "https://paper-api.alpaca.markets"


def _alpaca_get(url, params, head):
    st = OPT_SRC["alpaca"]
    st["calls"] += 1
    res = SESSION.get(url, params=params, headers=head, timeout=40)
    if res.status_code == 429:
        st["pause"] = time.time() + 60
        raise RuntimeError("분당 한도 (429)")
    if res.status_code in (401, 403):
        st["pause"] = time.time() + 1800
        raise RuntimeError("열쇠가 맞지 않음 (HTTP " + str(res.status_code) + ")")
    if res.status_code in (404, 422): raise OptSkip("그 종목을 안 다룸 (HTTP " + str(res.status_code) + ")")
    res.raise_for_status()
    body = res.json()
    return body if isinstance(body, dict) else {}
