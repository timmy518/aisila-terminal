"""체결 수신 작업 시작 조건."""
import threading

from streaming.lifecycle import start_thread
from credential_tags import _key_tag
from streaming.finnhub import _fh_run
from streaming.polling import POLL, POLLERS, _poll_run
from streaming.trades import FH


def start_sources(key):
    if not key: FH["state"] = "열쇠 없음"
    elif _key_tag(key) != FH["bad"] and not FH["thread"]:
        start_thread(FH, threading.Thread(target=_fh_run, args=(key,), daemon=True))
    for name, args in POLLERS.items():
        if not POLL[name]["thread"]:
            start_thread(POLL[name], threading.Thread(target=_poll_run, args=(name,) + args, daemon=True))
