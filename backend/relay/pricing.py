"""야후 체결 해석과 시세 갱신."""
import json
import math
import struct

from relay.protobuf import decode
from relay.state import LAST, LOCK, NEWS, STATE


def take_price(text):
    try:
        message = json.loads(text)
        if not isinstance(message, dict) or message.get("type") != "pricing":
            return
        payload = message.get("message")
        if not isinstance(payload, str):
            return
        quote = decode(payload)
    except (ValueError, IndexError, struct.error):
        return

    price = quote.get("price")
    symbol = quote.get("sym")
    if not symbol or price is None or not math.isfinite(price) or price <= 0:
        return
    with LOCK:
        STATE["seq"] += 1
        STATE["msgs"] += 1
        LAST[symbol] = [STATE["seq"], round(price, 6), quote.get("hours"), quote.get("time")]
    with NEWS:
        NEWS.notify_all()
