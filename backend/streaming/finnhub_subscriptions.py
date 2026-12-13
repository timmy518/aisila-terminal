"""Finnhub 구독 변경."""
import json

from streaming.finnhub_symbols import _fh_wanted


def update_symbols(ws, on):
    want = _fh_wanted()
    for sym in want - on: ws.send(json.dumps({"type": "subscribe", "symbol": sym.replace("-", ".")}))
    for sym in on - want: ws.send(json.dumps({"type": "unsubscribe", "symbol": sym.replace("-", ".")}))
    return want
