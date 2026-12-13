"""체결 수신 작업 시작 조건."""
import threading

from streaming.finnhub import _fh_run, _key_tag
from streaming.polling import POLL, POLLERS, _poll_run
from streaming.trades import FH


def start_sources(key):
    if not key: FH["state"] = "열쇠 없음"
    elif _key_tag(key) != FH["bad"] and not FH["thread"]:
        FH["thread"] = threading.Thread(target=_fh_run, args=(key,), daemon=True)
        FH["thread"].start()
    for name, args in POLLERS.items():
        if not POLL[name]["thread"]:
            POLL[name]["thread"] = threading.Thread(target=_poll_run, args=(name,) + args, daemon=True)
            POLL[name]["thread"].start()
