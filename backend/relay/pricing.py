"""야후 체결 해석과 시세 갱신."""
import json
import struct

from relay.protobuf import decode
from relay.state import LAST, LOCK, NEWS, STATE


def take_price(text):
    try:
        msg = json.loads(text)
        if msg.get("type") != "pricing": return
        t = decode(msg["message"])
    except (ValueError, KeyError, IndexError, struct.error): return
    if not t.get("sym") or not (t.get("price") or 0) > 0: return
    with LOCK:
        STATE["seq"] += 1; STATE["msgs"] += 1
        LAST[t["sym"]] = [STATE["seq"], round(t["price"], 6), t.get("hours"), t.get("time")]
    with NEWS: NEWS.notify_all()
